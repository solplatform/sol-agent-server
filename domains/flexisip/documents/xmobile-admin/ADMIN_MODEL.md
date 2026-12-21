# xmobile-admin — модель данных и права

> Admin API + MySQL `xmobile_sip` для дерева абонентов/админов. Flexisip SOCI читает пароли из той же таблицы. Каталог DNS — авторитет по лимиту аккаунтов домена.

Связанные файлы KB: `ADMIN_API.md`, `ADMIN_GEO.md`, `ADMIN_OPS.md`.

---

## 1. Роли

| Роль | SIP Digest | Admin API |
|------|------------|-----------|
| **subscriber** | да | нет |
| **admin** | да | да (меню в клиенте, если `/v1/admin/me` вернул admin) |

Отдельного enum `super_admin` нет. «Супер»-поведение = флаг **`can_grant_admin_create`**: админ может создавать других админов **и** выдавать им право создавать админов.

Флаги на `accounts`:

- `can_create_admins` — может создавать дочерних админов;
- `can_grant_admin_create` — может выставлять `can_create_admins` у дочерних.

---

## 2. Ветки (`owner_id`)

```
root (owner_id NULL, can_create_admins=1, can_grant_admin_create=1)
 ├── admin A (owner_id=root)
 │    ├── subscriber …
 │    └── admin A1 (owner_id=A)
 └── admin B
```

- Создание subscriber/admin: `owner_id` = действующий админ, либо явный `owner_id` (другой админ **в ветке** актёра — когда UI создаёт на вложенном уровне).
- Удаление / demote / смена прав: цель только **потомок** в ветке актёра, никогда снаружи.
- Root через API **не** удаляется.

UI дерева грузит **один уровень** за раз (`GET /v1/admin/children`), не полное рекурсивное дерево.

---

## 3. Квоты админа

`subscriber_quota` ограничивает число аккаунтов **во всём поддереве** админа (все глубины) плюс ещё незаполненную ёмкость, зарезервированную прямым дочерним админам. Считаются и admin, и subscriber. `NULL` = без лимита.

Определения:

| Метрика | Смысл |
|---------|--------|
| **used** (`subscriber_count`) | все не-удалённые **потомки** рекурсивно по `owner_id`, не только прямые дети |
| **allocated** (`allocated_subscriber_quota`) | по **прямым** дочерним админам: сумма `max(0, child.quota − used_under_child)` — остаток зарезервированной ёмкости |
| **left** | quota − used |
| **free** | quota − used − allocated |

Считать used/allocated только по верхнему уровню (прямые дети) **нельзя**: глубокие узлы под дочерними админами должны входить, иначе remainders родителя врут.

**Unlimited:** выдать ребёнку `NULL` / `clear_quota` может только актёр, у которого самого `subscriber_quota` is NULL. Иначе `403` / `unlimited_quota_forbidden`.

Создание аккаунта или выдача/поднятие квоты ребёнку сверх **free** родителя → `409` / `subscriber quota exceeded`.

В UI: used / limit / remainders; поле квоты всегда при create/edit admin; контрол «unlimited» — только если залогиненный админ сам unlimited.

Опционально: `comment` (VARCHAR 512) — заметка, видна всем админам, у которых аккаунт в ветке. Flexisip не использует.

---

## 4. Лимит домена (`max_accounts`)

Лицензионный потолок аккаунтов домена живёт в **каталоге** (`domain_records.max_accounts`), не в MySQL Admin.

- **Каталоговый** домен (есть строка в `domain_records`): Admin **всегда** проверяет account-quota у каталога (`managed:true`).
- **Обычный** домен (`managed:false`, строки нет): лимитов пользователей **нет**.
- Каталог не настроен/недоступен → fallback `max_accounts=9999` (не `503`).
- `max_accounts <= 0` → без ограничения.
- Кэш account-quota на стороне Admin: **1 час**.

**Вложенность на уровне домена:** квота подадмина — часть квоты вышестоящего и **не суммируется** линейно по всем админам. Доменную «экспозицию» растят только:

- **topmost** конечные квоты (нет конечной квоты выше по дереву) — каждая даёт `1 + quota` (сам админ + места под ним);
- аккаунты вне конечных квот (бесконечные ветки) — по 1 за аккаунт.

Создание/поднятие квоты **внутри** конечной ветки домен-лимит не трогает (только free родителя). `409 domain_account_limit` — когда операция **увеличивает** доменную экспозицию выше `max_accounts` или фактическое число аккаунтов упирается в лицензию.

Список существующих аккаунтов квотами **не скрывается** (квота про рост, не про видимость).

| Ситуация | List | Create / grant |
|----------|------|----------------|
| каталог активен, операция не растёт за лимит | normal | normal |
| операция увеличивает экспозицию домена выше `max_accounts` | normal | `409 domain_account_limit` (+ `domain`, `max_accounts`, `current`, `projected`) |
| каталоговый домен неактивен | empty `accounts` | `403 domain_disabled` |
| каталог недоступен / ошибка | normal (fallback 9999) | normal до 9999; выше `409 domain_account_limit` |
| обычный домен (`managed:false`) | normal | normal (без лимитов) |

Стабильные коды для клиента: `domain_account_limit`, `domain_disabled`, `domain_quota_check_failed`.

Секрет доступа к каталогу — **тот же** register-env узла, что у Flexisip (не дублировать hash в env Admin).

---

## 5. Схема MySQL (суть)

БД: `xmobile_sip` (utf8mb4).

### `accounts`

Одна SIP-идентичность `login@domain`.

| Поле | Назначение |
|------|------------|
| `domain`, `login` | UNIQUE `(login, domain)` |
| `password` | HA1 hex (MD5 Digest) или cleartext при `algorithm=CLRTXT`; max 128 |
| `algorithm` | `CLRTXT` \| `MD5` \| `SHA-256` (default MD5) |
| `role` | `subscriber` \| `admin` |
| `owner_id` | родитель-админ; NULL = root |
| `can_create_admins`, `can_grant_admin_create` | см. §1 |
| `subscriber_quota` | NULL = unlimited |
| `comment` | опциональная заметка |
| `activated` | 0 → REGISTER не проходит |
| `deleted_at` | soft-delete UTC; SOCI игнорирует строку |

### `admin_sessions`

| Поле | Назначение |
|------|------------|
| `token` | CHAR(64), PK |
| `account_id` | FK → accounts |
| `expires_at` | UTC |

Flexisip SOCI (типичный запрос):

```sql
SELECT password, algorithm FROM accounts
WHERE login = :id AND domain = :domain
  AND activated = 1 AND deleted_at IS NULL
```

Пользователь БД для Flexisip — **только SELECT** на `accounts`. Пользователь Admin — полный DML на `xmobile_sip.*`.

---

## 6. Связь с Flexisip: пароли и REGISTER

Смена пароля (self-service или PATCH админом) пишет в ту же строку `accounts`. Эффект на SIP:

1. **Credential cache Flexisip** должен быть выключен: `[module::Authentication] cache-expire=0`. При default `1800` до получаса принимается **старый** пароль, новый даёт 403 на REGISTER — API уже вернул 200, кажется «сломано».
2. Уже зарегистрированный телефон держит **binding в Redis** до следующего refresh/expiry. UI может ещё показывать «зарегистрирован» — это **визуально**, не баг: новый REGISTER со старым паролем → 401/403, звонки не проходят.
3. **Не** чистить ключи Registrar (`fs:{login}@{domain}`) при смене пароля. Чтобы отрезать устройство сразу — `activated=0` (REGISTER падает немедленно).

Self-service смена пароля абонентом (без admin-токена): `POST /v1/account/password` — см. `ADMIN_API.md`.
