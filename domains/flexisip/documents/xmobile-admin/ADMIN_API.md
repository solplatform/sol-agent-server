# xmobile-admin — HTTP API

Base: `https://{domain}:8092` (leaf-сертификат каталога, DNS SAN = domain). Если TLS не задан — возможен plain HTTP (lab). Времена — UTC ISO-8601.

Ошибки: `{ "error": "…", "code": "…" }` при 4xx/5xx (часть ответов только `error`).

Модель прав и квот: `ADMIN_MODEL.md`. Гео-детали: `ADMIN_GEO.md`.

---

## 1. Служебное

| Method | Path | Auth | Notes |
|--------|------|------|-------|
| GET | `/health` | нет | liveness |
| GET | `/v1/admin/myip` | нет | IP клиента из запроса → `{ "ip": "…" }` |

---

## 2. Auth админа

`POST /v1/admin/login`

```json
{ "domain": "<domain>", "login": "admin", "password": "…" }
```

→ `{ "token", "expires_at", "me" }`

Дальше: `Authorization: Bearer <token>` или `X-Admin-Token`.

| Method | Path | Notes |
|--------|------|-------|
| POST | `/v1/admin/logout` | инвалидация токена |
| GET | `/v1/admin/me` | текущий админ + capabilities; есть `subscriber_count`, `allocated_subscriber_quota` |

TTL сессии задаётся env (`SESSION_TTL_HOURS`, default 12).

---

## 3. Self-service смена пароля (абонент)

`POST /v1/account/password` — **без** admin-токена. Владелец доказывает текущим паролем (абоненты в Admin API не логинятся).

```json
{
  "domain": "<domain>",
  "login": "100",
  "current_password": "old",
  "new_password": "new"
}
```

→ `200 { "ok": true }`

Пишет те же колонки `password` + `algorithm`, что PATCH админом. Flexisip читает через SOCI — см. `ADMIN_MODEL.md` §6 (`cache-expire=0`).

| Status | Error | Смысл |
|--------|-------|--------|
| 400 | `domain, login, current_password, new_password required` | пустое поле |
| 400 | `new_password too long` | > 128 (длина колонки) |
| 401 | `invalid credentials` | нет аккаунта или неверный текущий пароль (считается failed attempt) |
| 403 | `account disabled` | пароль верен, аккаунт выключен (проверка после match) |
| 429 | `too many attempts` | > 10 неудач для `domain/login` с одного IP за 10 мин; счётчик сбрасывается успехом |
| 500 | `update failed` | БД |

---

## 4. Дерево и аккаунты

Предпочтительно `GET /v1/admin/children` (один уровень). Поиск/пагинации пока нет.

| Method | Path | Notes |
|--------|------|-------|
| GET | `/v1/admin/children?parent_id=` | прямые дети `parent_id` (default: self); `child_count`; также `parent_subscriber_count`, `parent_allocated_subscriber_quota` |
| GET | `/v1/admin/branch` | полное рекурсивное дерево (legacy; gated) |
| POST | `/v1/admin/subscribers` | `{login, password, domain?, owner_id?}` — `owner_id` в ветке актёра |
| PATCH | `/v1/admin/subscribers/{id}` | `{password?, activated?}` |
| DELETE | `/v1/admin/subscribers/{id}` | soft-delete в ветке |
| POST | `/v1/admin/admins` | дочерний админ; права/квота |
| PATCH | `/v1/admin/admins/{id}` | права, квота, demote, password |
| DELETE | `/v1/admin/admins/{id}` | soft-delete в ветке |

В ответах по аккаунту: `subscriber_quota`, `subscriber_count` (все потомки), `comment`, `child_count` (прямые дети). `allocated_subscriber_quota` — **остаток** зарезервированной ёмкости у прямых дочерних админов.

### POST `/v1/admin/admins`

```json
{
  "login": "ops1",
  "password": "…",
  "can_create_admins": false,
  "can_grant_admin_create": false,
  "subscriber_quota": 50
}
```

- Нужен `can_create_admins` у актёра.
- Выставить ребёнку `can_create_admins` / `can_grant_admin_create` — только если у актёра `can_grant_admin_create`.
- Пропуск `subscriber_quota` (unlimited) — только если актёр сам unlimited; иначе `403` / `unlimited_quota_forbidden`.

### PATCH `/v1/admin/admins/{id}`

```json
{
  "can_create_admins": true,
  "can_grant_admin_create": false,
  "subscriber_quota": 10,
  "clear_quota": false,
  "activated": true,
  "password": "optional-new",
  "demote_to_subscriber": false
}
```

- `clear_quota: true` — только unlimited-актёр.

Квоты домена и ветки: `ADMIN_MODEL.md` §3–4. Типичные 409: `subscriber quota exceeded`, `domain_account_limit`.

---

## 5. Гео (кратко)

Без auth (кроме update):

| Method | Path | Notes |
|--------|------|-------|
| GET | `/v1/admin/geo?ip=` | lookup IP → country/region/city |
| GET | `/v1/admin/geo/list` | полная иерархия из hierarchy-кэша |
| GET | `/v1/admin/geo/countries` | список стран (dropdown) |
| GET | `/v1/admin/geo/regions?country=` или `?country_id=` | регионы |
| GET | `/v1/admin/geo/cities?country=&region=` или `?region_id=` | города |
| POST | `/v1/admin/geo/update` | **auth** — скачать Sypex + пересобрать hierarchy |

Подробности, клиентский кэш, правила: `ADMIN_GEO.md`.

---

## 6. Internal: Firebase key

`GET /internal/firebase-key?domain=<domain>`

Прокси к каталогу `/v1/domains/firebase-key`. Учётные данные каталога — из register-env узла (тот же файл, что у Flexisip).

| Status | Error | Смысл |
|--------|-------|--------|
| 400 | `domain parameter required` | нет param |
| 503 | `DNS URL not configured` | нет URL каталога в env |
| 503 | `DNS unavailable` | каталог недоступен |

Успех: 200, body = JSON service account (как firebase-service-account.json).

Назначение: при старте Flexisip узел забирает ключ FCM и кладёт в tmpfs (chmod 600) для `module::PushNotification`.
