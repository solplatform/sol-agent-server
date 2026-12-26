# xmobile-admin — runtime и интеграция

Admin API ставится **на каждый обменник вместе с Flexisip** (или на общую БД ветки). Без Admin + MySQL + SOCI нет коммерческого управления абонентами.

---

## 1. Роль в стеке

| Компонент | Назначение |
|-----------|------------|
| MySQL/MariaDB `xmobile_sip` | `accounts` + `admin_sessions` |
| xmobile-admin `:8092` | дерево админов, self-service password, geo, proxy firebase-key |
| Flexisip SOCI | Digest REGISTER из тех же `accounts` |
| Каталог DNS | `max_accounts`, firebase-key, resolve; секрет — register-env узла |

Клиент по умолчанию строит Admin URL как `https://{domain}:8092`. Override в каталоге (`admin_api_url`) опционален; пустое → тот же default.

TLS: leaf каталога (DNS SAN = domain), по возможности **те же** cert/key, что у SIPS Flexisip (один источник, без копий). Пользователь процесса Admin должен читать файлы ключей.

---

## 2. Процесс и порты

- Слушает **8092** (HTTPS при заданных `TLS_*`).
- Systemd unit: пользователь системы `xmobile`, `Restart=on-failure`.
- Дополнительно подключается register-env каталога (read-only), чтобы не дублировать `XMOBILE_DNS_*` / access hash в admin-env.

Health:

```bash
curl -kfsS https://PLACEHOLDER_ADMIN_HOST/health
# localhost: SAN сертификата = domain, поэтому -k
```

---

## 3. Переменные окружения (admin)

| Переменная | Смысл | Default / заметка |
|------------|--------|-------------------|
| `LISTEN` | bind | `:8092` |
| `MYSQL_DSN` | DSN MySQL | обязателен |
| `SESSION_TTL_HOURS` | TTL admin-сессии | `12` |
| `GEO_DB_PATH` | `SxGeoCity.dat` | путь установки geo |
| `TLS_CERT_FILE` / `TLS_KEY_FILE` | HTTPS | те же, что у Flexisip, если возможно |
| `CORS_ALLOW_ORIGINS` | CORS | опционально |
| `SXGEO_CITY_URL` / `SXGEO_INFO_URL` | URL обновления Sypex | официальные Sypex |
| `GEO_UPDATE_DIR` | каталог geo-артефактов | путь установки |

**Не** класть DNS access hash в admin-env: читать из **register-env узла** (общий с агентом регистрации Flexisip/каталога).

---

## 4. MySQL: пользователи

| Пользователь | Права |
|--------------|--------|
| app (Admin) | SELECT/INSERT/UPDATE/DELETE на `xmobile_sip.*` |
| flexisip | **только SELECT** на `xmobile_sip.accounts` |

Схема: `ADMIN_MODEL.md` §5. Seed lab-аккаунтов — вне RAG; HA1 = `MD5(login:domain:password)` при `algorithm=MD5`.

Flexisip:

```ini
[module::Authentication]
db-implementation=soci
soci-backend=mysql
soci-connection-string=db=xmobile_sip user=flexisip password='…' host=… port=…
soci-password-request=SELECT password, algorithm FROM accounts WHERE login = :id AND domain = :domain AND activated = 1 AND deleted_at IS NULL
cache-expire=0
```

`cache-expire=0` обязателен для предсказуемой смены пароля (см. `ADMIN_MODEL.md` §6).

---

## 5. Geo runtime

- Файлы базы и hierarchy в каталоге geo установки; владелец — пользователь `xmobile`.
- Timer/oneshot: периодическое обновление Sypex + пересбор hierarchy (см. `ADMIN_GEO.md`).
- Пустая или битая база → geo endpoints деградируют (пустые ответы / 503) — проверить размер `.dat` и лог обновления, затем рестарт Admin при необходимости.

---

## 6. Firebase key для Push

Flexisip на старте может запросить у Admin `GET /internal/firebase-key?domain=…` (auth hash каталога), сохранить JSON в tmpfs и указать путь в `firebase-service-accounts`. Admin лишь проксирует каталог; секрет каталога один на узел.

---

## 7. Типичные сбои

| Симптом | Куда смотреть |
|---------|----------------|
| Admin не стартует | `MYSQL_DSN`, доступность БД, порт 8092 занят, journal сервиса |
| Вход `admin` → 401 `invalid credentials` («логин или пароль неверные») | нет строки `login='admin' AND domain='<domain>'` (`deleted_at IS NULL`) или `password` ≠ `MD5('admin:<domain>:<password>')`; пересоздать пароль SQL-upsert из `quickstart/06-3b-admin-user.md`, проверить `POST /v1/admin/login` |
| Вход `admin` → 403 `not an admin` | `accounts.role != 'admin'` или `activated=0` → тот же SQL-upsert (`quickstart/06-3b-admin-user.md`) |
| REGISTER 403 после смены пароля | `cache-expire` у Flexisip ≠ 0 |
| 409 при создании абонента | квота ветки или `domain_account_limit` / каталог |
| 503 create, пустой list | каталог недоступен (`domain_quota_check_failed`) |
| Geo пустой | база не загружена; частный IP; устаревший `.dat` |
| TLS на 8092 | права user `xmobile` на cert/key; SAN = domain |
| Бинарник «file format» | нужен linux/amd64 ELF |

---

## 8. Логическая раскладка на узле

```
/opt/xmobile/admin/          # бинарник, geo/, вспомогательные scripts
/etc/xmobile/                # admin.env (секреты БД/TLS paths)
/etc/…-dns-register.env      # секрет каталога (shared, не копия hash в admin.env)
```

Точные пути на конкретном хосте задаёт оператор; для RAG важны роли каталогов, не домашние директории.
