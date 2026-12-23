# XMobile exchange node — installation

Полная установка **обменника**: Flexisip (SIP/IM), Redis registrar, Coturn, MediaRelay, Push (FCM), flexisip-conference (группы + A/V), LIME (E2E), HTTP file-transfer, xmobile-admin (абоненты/квоты/geo).

Целевая среда продукта: **VPS/хостинг с публичным IP**. Узел за домашним NAT/DMZ — только lab; отличия отмечены отдельно.

Связанные KB: `FLEXISIP_KB.md`, `ADMIN_MODEL.md`, `ADMIN_API.md`, `ADMIN_GEO.md`, `ADMIN_OPS.md`.

---

## 1. Что должно получиться

На одном обменнике (минимум):

| Компонент | Назначение |
|-----------|------------|
| Flexisip proxy | REGISTER, INVITE, MESSAGE, federation hooks |
| Redis | Registrar bindings (+ push metadata) |
| MySQL/MariaDB `xmobile_sip` | Аккаунты, HA1, дерево админов |
| xmobile-admin `:8092` | CRUD абонентов, квоты, **Sypex Geo** (IP→город для рекламы) |
| Coturn | STUN/TURN UDP 3478 + relay |
| MediaRelay (в Flexisip) | SDP masquerading / RTP relay |
| Push module | FCM HTTP v1 |
| flexisip-conference | Групповые чаты, factory/focus, A/V |
| RegEvent | RFC 3680 для междоменного FlexisipChat |
| lime-server (HTTPS) | X3DH keys, E2E IM |
| HTTP file-transfer | Вложения в чатах (digest, лимит 50 МБ) |
| Каталог DNS | Resolve IP, `lime_server_url`, `turn_enabled`, `max_accounts` — **артефакт, сейчас не требуется** |

Клиент ходит на **имя домена** (identity); TCP dial — на `primary_external_ip` из каталога. Identity ≠ route.

---

## 2. Quick start

Полный пошаговый план установки вынесен в отдельный файл: [quickstart.md](quickstart.md).

---

## 3. Требования

### 3.1. Сервер

- Linux **amd64**
- Публичный маршрутизируемый IPv4 (VPS) **или** lab: WAN + DNAT/DMZ на хост
- Docker (Flexisip, Redis, Coturn, conference — типичный путь lab/prod-образов)
- MySQL/MariaDB (host или контейнер)
- nginx + PHP-FPM (LIME + file-transfer)
- systemd
- Go 1.26+ (для сборки xmobile-admin)
- Python3 + `google-auth` (OAuth FCM v1 на хосте Flexisip)

### 3.2. Порты (firewall / DNAT)

| Протокол | Порт | Сервис |
|----------|------|--------|
| TCP | 5060 | SIP |
| TLS | 5061 | SIPS |
| UDP | 3478 | STUN/TURN |
| UDP | 49152–49252 | Coturn relay (расширяемо) |
| UDP | 10000–20000 | MediaRelay |
| TCP | 8092 | xmobile-admin |
| TCP 443 | HTTPS | LIME + file-transfer на identity-domain |
| localhost TCP | 6064 | conference (не снаружи) |
| localhost TCP | 6065 | RegEvent (не снаружи) |
| localhost TCP | 6379 | Redis registrar (**только 127.0.0.1**, наружу не открывать) |

### 3.3. Домен и каталог

> **Каталог DNS — артефакт:** в текущем сценарии не настраивается и не используется. Достаточно A-записи identity-домена `<domain>` → IPv4 сервера (нужна для TLS-сертификата Certbot и входа клиента). В параметре `<public-ip>` допустимы IPv4 или домен (например, `sip.solplatform.pro`) — домен обязателен для SSL/TLS.

- Домен(ы) identity заведены в каталоге (`ours:true`, `active:true`).
- В resolve должны быть (по мере готовности): `primary_external_ip`, `turn_enabled=true`, `lime_server_url`, при необходимости `admin_api_url` (пусто → клиент сам `https://{domain}:8092`).
- `max_accounts` — лицензионный потолок; Admin читает его через account-quota API каталога.

### 3.4. Секреты (заранее)

- Root/пароли MySQL; пользователь `flexisip` (SELECT only) и app-user Admin.
- Firebase project: `google-services.json` в клиенте; service account JSON для сервера.
- TLS: leaf с **DNS SAN = domain** (каталожный CA для псевдо-доменов или LE для «настоящих» — по политике узла). IP в сертификат **не** писать.

---

## 4. Порядок работ (рекомендуемый)

1. MySQL: схема `xmobile_sip` + пользователи  
2. Каталог: домен, IP, флаги  
3. TLS cert/key на узел  
4. Redis + Flexisip proxy (SOCI auth, Registrar, Router `fork-late`, MediaRelay)  
5. Coturn  
6. xmobile-admin + geo DB  
7. Push (FCM) + `cache-expire=0`  
8. RegEvent + conference  
9. LIME HTTPS  
10. File-transfer  
11. Каталог: `lime_server_url`, `turn_enabled`  
12. E2E-проверки  

Не включать `fallback-route` и domain-whitelist на INVITE. Cross-domain звонки маршрутизирует клиент по каталогу.

---

## 5. MySQL — абоненты

### 5.1. Схема

БД `xmobile_sip` (utf8mb4). Таблицы:

- **`accounts`** — `login`+`domain` unique; `password` (HA1/CLRTXT); `algorithm`; `role` subscriber|admin; `owner_id`; флаги `can_create_admins` / `can_grant_admin_create`; `subscriber_quota`; `comment`; `activated`; `deleted_at`
- **`admin_sessions`** — token, account_id, expires_at

Полная семантика ролей/квот: `ADMIN_MODEL.md`.

### 5.2. Пользователи БД

| User | Права |
|------|--------|
| app (Admin) | DML на `xmobile_sip.*` |
| `flexisip` | **только SELECT** на `accounts` |

### 5.3. Seed

Первый root-admin xmobile-admin (`login='admin'`, `role='admin'`, `owner_id=NULL`, `can_create_admins=1`, `can_grant_admin_create=1`) создаётся SQL на шаге 6 (`quickstart/06-3b-admin-user.md`); пароль администратора xmobile-admin (`<admin-password>`, он же для входа в SolSIP) спрашивается у пользователя, в `accounts.password` пишется HA1 = `MD5('admin:<domain>:<password>')`.
Тестовые subscriber создаются через Admin API после его запуска.
HA1 для MD5: `MD5(login:domain:password)` — отдельно на каждый identity-domain (если один логин на нескольких доменах — несколько строк).

Lab-only строки с domain=IP/alias — не продуктовый путь; в проде domain = имя из каталога.

---

## 6. Flexisip proxy

### 6.1. Authentication (SOCI)

```ini
[module::Authentication]
enabled=true
auth-domains=<domain>
realm=
db-implementation=soci
soci-backend=mysql
soci-connection-string=db=xmobile_sip user=flexisip password='…' host=… port=…
soci-password-request=SELECT password, algorithm FROM accounts WHERE login = :id AND domain = :domain AND activated = 1 AND deleted_at IS NULL
cache-expire=0
# lab: digest только на REGISTER; prod-политика фильтров — отдельно
filter=request.method == 'REGISTER'
available-algorithms=MD5
disable-qop-auth=true
no-403=false
```

`auth-domains=<domain>` обязателен: без него Flexisip молча не обрабатывает REGISTER. `realm=` пустой → challenge = From-domain.

`cache-expire=0` обязателен: иначе смена пароля через Admin/self-service до ~30 мин выглядит «сломанной».

### 6.2. Registrar (Redis)

```ini
[module::Registrar]
enabled=true
reg-domains=<domain>
db-implementation=redis
redis-server-domain=127.0.0.1
redis-server-port=6379
max-expires=31536000
min-expires=60
max-contacts-by-aor=1
max-contacts-per-registration=1
enable-gruu=true
unique-id-parameters=+sip.instance
```

**Персистентность Redis обязательна:** named volume + AOF (см. `quickstart/03-1-run.md`). В Redis лежат все bindings `fs:<user>@<domain>` и привязка `fs:conference-focus@<domain>`; при рестарте/пересоздании контейнера без volume они теряются — входящие и группы → 404, а из-за `max-expires=31536000` клиенты не перерегистрируются до открытия приложения. Flexisip 2.6 не поддерживает пароль к Redis (`redis-server-domain/port/timeout`) — поэтому порт публикуется только на `127.0.0.1`. Миграция существующего Redis — §10.5.

В `[global]`: **стабильный** `unique-id` (16 hex). Иначе pub-GRUU пустой → conference 603 Decline.

### 6.3. Router / Push-ready

```ini
[stun-server]
enabled=false

[module::DoSProtection]
enabled=false

[module::SanityChecker]
enabled=true

[module::NatHelper]
enabled=true
nat-traversal-strategy=contact-correction

[module::Router]
enabled=true
fork-late=true
parent-domain-fallback=false
call-fork-timeout=45
call-fork-current-branches-timeout=45
# НЕ задавать fallback-route
```

### 6.4. Forward (без domain whitelist)

```ini
[module::Forward]
enabled=true
default-transport=tcp
add-path=false
filter=!(request.method == 'SUBSCRIBE' && request.uri.domain contains 'linphone.org')
```

`routes-config-path` — только для `conference-focus` / `conference-factory` на чужие домены (имена доменов, не IP; адреса в `/etc/hosts` контейнеров из sync каталога).

### 6.5. MediaRelay

```ini
[module::MediaRelay]
enabled=false
# MediaRelay 2.6: iptables/FLEXISIP и падения на fork; STUN/TURN — Coturn.
```

### 6.6. RegEvent / regevent

```ini
[module::RegEvent]
enabled=true
filter=request.uri.domain in '<domain>'
regevent-server=sip:127.0.0.1:6065;transport=tcp
```

Отдельный контейнер `xmobile-flexisip-regevent` (`etnperlong/flexisip:latest --server regevent -c /usr/local/etc/flexisip/flexisip.conf`) слушает `:6065`; он отвечает на `SUBSCRIBE event:reg` (антиспам PLACEHOLDER_PROD_SERVER проверяет регистрацию вызывающего). Без него антиспам вернёт `403 Caller not registered`.

### 6.7. Transports / TLS

```ini
[global]
transports=sip:<domain>:5060;transport=tcp;maddr=* sips:<domain>:5061;maddr=*;tls-verify-incoming=0;tls-verify-outgoing=0
aliases=<domain> <public-ip> localhost
```

**Не использовать `transports=sip:* sips:*`**: wildcard делает `Agent::isUs(dest)` истинным для любого адреса, и `module::Forward` отвечает `482 Loop Detected` на cross-domain запросы.
SIPS на 5061; для TCP на 5060 явно `transport=tcp` (голый `sip:…:5060` открывает UDP+TCP и на 2.6 ломал fork).
Path/Record-Route advertize **DNS-имя** домена, совпадающее с SAN сертификата (не «голый» WAN IP).
Lab за NAT: bind на LAN, в URI — публичная идентичность; hairpin на роутере даёт артефакты Contact/STUN — сигнализация через `contact-correction` + живой TLS flow.

### 6.8. Версия

Pin **Flexisip 2.6.x**. Edge 2.7 alpha в lab давал process restart на inter-domain fork.

---

## 7. Coturn

- UDP 3478 + relay-диапазон (по умолчанию ~49152–49252 → порядка 50 релэй-звонков на ноду).
- **Два режима сервера** (установщик спрашивает `<server-mode>` на шаге 5):
  - `vps` — обычный VPS с публичным IP: `external-ip=<public IPv4>`;
  - `nat` — сервер за NAT/DNAT: `external-ip=<public IPv4>/<private IPv4>`.
  Публичный адрес берётся из `<public-ip>` (IPv4 или домен — резолвится в IP); приватный — `<private-ip>` (спрашивается только в режиме `nat`).
- В `/etc/turnserver.conf` пишется маркер `# solagent-mode: <server-mode>`, а `checkCommand` шага 5 сверяет его + процесс `turnserver`. Поэтому смена режима = «Сбросить установку» → выбрать другой `<server-mode>` → выполнить шаг 5 (конфиг TURN перезапишется с бэкапом и Coturn перезапустится); остальные шаги при этом пропустятся по своим checkCommand.
- Lab часто `no-auth`; **продукт** — TURN REST / auth-secret, креды не в APK.
- В каталоге у **всех** рабочих доменов `turn_enabled=true` (иначе «дозвон есть, звука нет» при жёстком NAT).

Клиент: STUN host = **домен** каталога (резолв в IP); ICE on; default candidate = host (`dont_default_to_stun_candidates`); TURN = home exchange, не callee SIP route.

---

## 8. xmobile-admin

### 8.1. Исходники, сборка и unit

Публичный исходный код (минимальное дерево для сборки):

```text
https://github.com/solplatform/xmobile-admin
```

На сервере (нужны Git и Go, версия не ниже указанной в `go.mod`):

```bash
git clone https://github.com/solplatform/xmobile-admin.git
cd xmobile-admin
# linux/amd64 — типичный VPS
go build -o xmobile-admin ./cmd/server
# если main-пакет в другом path — см. README репозитория

sudo install -d -m 755 /opt/xmobile/admin
sudo install -m 755 xmobile-admin /opt/xmobile/admin/xmobile-admin
```

Обновление версии:

```bash
cd xmobile-admin
git pull
go build -o xmobile-admin ./cmd/server
sudo install -m 755 xmobile-admin /opt/xmobile/admin/xmobile-admin
sudo systemctl restart xmobile-admin
```

Либо скачать готовый бинарник из [Releases](https://github.com/solplatform/xmobile-admin/releases), если артефакт выложен.

**Runtime**

- Слушает `:8092`, user `xmobile`, env-файл с `MYSQL_DSN`, путями TLS и geo.
- TLS: leaf SAN=domain; права чтения cert/key у `xmobile` (лучше те же файлы, что у Flexisip).
- Systemd unit: `ExecStart=/opt/xmobile/admin/xmobile-admin`, `Restart=on-failure`.

Секреты и lab-seed в публичный репозиторий **не** входят — только example-конфиги и код.

### 8.2. Geo (Sypex) — IP → город для рекламы

Встроенная **локальная** БД на узле Admin: по IP клиента определяется страна / регион / город (и при наличии lat/lng). Нужна для **рекламных** сценариев (таргет, автозаполнение geo в UI), без внешних Geo API и без runtime-permission геолокации на телефоне.

Стек:

| Артефакт | Назначение |
|----------|------------|
| `SxGeoCity.dat` | бинарный lookup IP → город (Sypex Geo City, бесплатная база) |
| Hierarchy JSON | dropdown: страны → регионы → города (из TSV SxGeo_Info) |
| TSV (`country` / `region` / `city`) | сырьё для пересборки hierarchy |

Клиент: `GET /v1/admin/myip` → свой IP → `GET /v1/admin/geo?ip=…` → кэш в отдельных geo-prefs (TTL 24 ч). Cascade dropdown: countries → regions by id → cities by id. Подробности API: `ADMIN_GEO.md` / `ADMIN_API.md`.

**Почему Sypex:** хорошая точность РФ/СНГ, без лицензионного ключа, без исходящих запросов с телефона, без блокировок сторонних API.

#### 8.2.1. Env Admin

| Переменная | Смысл |
|------------|--------|
| `GEO_DB_PATH` | абсолютный путь к `SxGeoCity.dat` |
| `GEO_UPDATE_DIR` | каталог: `.dat`, hierarchy JSON, TSV, `update.log` |
| `SXGEO_CITY_URL` | zip city-базы (default — официальный Sypex) |
| `SXGEO_INFO_URL` | zip TSV info (default — официальный Sypex) |

Каталог geo: владелец = user процесса Admin (`xmobile`), процесс должен читать `.dat` и hierarchy при старте и после update.

#### 8.2.2. Первичная установка базы

1. Создать `GEO_UPDATE_DIR`, права на user Admin.  
2. Скачать **SxGeoCity** zip → извлечь `.dat` → атомно положить как `SxGeoCity.dat` (или имя из `GEO_DB_PATH`).  
3. Скачать **SxGeo_Info** zip → TSV в подкаталог info.  
4. Собрать hierarchy JSON утилитой builder из TSV (country / region / city).  
   - В `city.tsv` английское имя — **отдельная** колонка (не путать с русским полем).  
5. Рестарт Admin (если нет hot-reload базы) — иначе endpoints отдают пусто/503.  
6. Размер `.dat` ориентир **> ~15 MB**; маленький файл = битая/неполная база.

Без `.dat` lookup не работает; без hierarchy — пустые dropdown countries/regions/cities (lookup по IP может ещё жить).

#### 8.2.3. Обновление базы

База Sypex обновляется у вендора roughly **ежемесячно**. На узле — не реже раза в месяц, иначе города «плывут» (типичный кейс: IP определяется как столица вместо фактического города).

**Способы:**

| Способ | Как |
|--------|-----|
| API | `POST /v1/admin/geo/update` с Bearer admin-токеном — скачивает zip'ы, пересобирает hierarchy, атомарно подменяет файлы |
| Скрипт/oneshot | тот же pipeline offline: download city zip + info zip → extract `.dat` → builder hierarchy → log в `update.log` |
| Timer | systemd timer (например daily или `OnUnitActiveSec=1d` / cron 1-е число месяца) → тот же скрипт |

После update:

- файлы в `GEO_UPDATE_DIR` обновлены, `update.log` содержит успех/ошибку;
- при необходимости `systemctl restart xmobile-admin` (если процесс держит mmap/старый fd);
- клиентский кэш 24 ч — новый город у пользователя появится после expiry кэша или сброса **только** geo-prefs (не полный clear приложения).

Не прерывать update посередине: писать во временные файлы и заменять атомарно (как в штатном update-скрипте).

#### 8.2.4. Что отдаёт API (для приёмки)

```bash
# IP глазами сервера (localhost: SAN сертификата = domain, поэтому -k)
curl -kfsS https://PLACEHOLDER_ADMIN_HOST/v1/admin/myip

# Lookup (подставить публичный IP клиента, не RFC1918)
curl -kfsS "https://PLACEHOLDER_ADMIN_HOST/v1/admin/geo?ip=<public-ip>"

# Dropdown
curl -kfsS https://PLACEHOLDER_ADMIN_HOST/v1/admin/geo/countries
curl -kfsS "https://PLACEHOLDER_ADMIN_HOST/v1/admin/geo/regions?country_id=<id>"
curl -kfsS "https://PLACEHOLDER_ADMIN_HOST/v1/admin/geo/cities?region_id=<id>"
```

Loopback и частные IP → **пустой** geo (ожидаемо). VPN/прокси-IP могут резолвиться «не туда» или в пустоту — ограничение базы, не баг Admin.

#### 8.2.5. Правила продукта (geo)

1. Только серверный Sypex — клиент **не** ходит во внешние Geo API.  
2. Не запрашивать permission геолокации у пользователя.  
3. Кэш на клиенте TTL 24 ч; сброс — только geo-prefs, **не** `pm clear` / полный clear prefs (сотрёт аккаунты и чаты).  
4. Пустой lookup — нормальный UX (поля пустые), не падать.  
5. Базу держать свежей (≤ порядка месяца).

### 8.3. Проверка Admin + Geo

```bash
curl -kfsS https://PLACEHOLDER_ADMIN_HOST/health
# login → token → GET /v1/admin/me
# POST /v1/admin/subscribers — тестовый абонент

# Geo
ls -lh "$GEO_UPDATE_DIR"/SxGeoCity.dat          # размер адекватный
tail -n 20 "$GEO_UPDATE_DIR"/update.log          # последний update OK
curl -kfsS "https://PLACEHOLDER_ADMIN_HOST/v1/admin/geo?ip=<public-ip>"
curl -kfsS https://PLACEHOLDER_ADMIN_HOST/v1/admin/geo/countries | head
```

| Симптом | Действие |
|---------|----------|
| geo 503 / пусто всегда | нет `.dat` или Admin не видит `GEO_DB_PATH`; рестарт после установки |
| страны/города пустые, IP-lookup ок | нет hierarchy JSON — пересобрать из TSV |
| «все в Москве» | устаревшая база — `POST /geo/update` или timer/скрипт |
| после update без изменений | процесс держит старый файл — restart Admin |
| клиент «забыл» geo после отладки | сбросили весь prefs — восстанавливать аккаунты; для geo только clear geo-prefs |

Модель API и квот: `ADMIN_API.md`, `ADMIN_MODEL.md`. После создания абонента — REGISTER с телефона (SOCI).

---

## 9. Push (FCM) — серверная часть

Flexisip шлёт data-message через **FCM HTTP v1**. Нужны: service account JSON, Python `google-auth` на хосте, модуль Push в `flexisip.conf`, и JSON **в tmpfs до старта** Flexisip.

Клиентская сторона (APK, `pn-prid`) здесь не разбирается.

### 9.1. Service account JSON

JSON ключа service account Firebase/Google Cloud (`type`, `project_id`, `private_key`, `client_email`, …).  
**Project number** (число, не `project_id`) — первый сегмент в `firebase-service-accounts`; установщик определяет его автоматически из service account JSON через Firebase Management API (`projects.get` → `projectNumber`), пользователю ничего вводить не нужно.

Ключ на SIP-узел **не** кладётся постоянно на диск. Рабочая схема: при каждой загрузке ОС JSON заново забирается через Admin и пишется в **tmpfs** (`/dev/shm`), затем стартует Flexisip.

Где лежит сам файл: на DNS-хосте (`xmobile-dns`), в таблице `firebase_keys.firebase_key_path`
(например `PLACEHOLDER_DEPLOY_PATH/xmobile-flexisip/secrets/firebase-service-account.json`, постоянный диск).
SIP-узел получает его копию только в tmpfs.

Источник JSON:

- Admin: `GET /internal/firebase-key?domain=<identity-domain>` → `200`, body = сырой JSON.
- Заголовки авторизации не нужны: на стороне `xmobile-dns` проверяется только существование домена.

### 9.2. Tmpfs: путь и смысл

| Параметр | Значение |
|----------|----------|
| Путь на хосте | `/dev/shm/firebase-service-account.json` |
| Тип ФС | tmpfs (RAM) |
| После reboot | файл **исчезает** — его снова создаёт boot-скрипт |
| Права | `chmod 600`, владелец = user процесса Flexisip (или readable им) |

Зачем tmpfs: private key не лежит на постоянном диске между перезагрузками; меньше следа в backup/snapshot диска. Цена — **обязательный** fetch при каждом boot **до** старта proxy.

Не коммитить JSON в git. Не world-readable.

```bash
TARGET=/dev/shm/firebase-service-account.json
sudo curl -skf -m 10 "https://PLACEHOLDER_ADMIN_HOST/internal/firebase-key?domain=${DOMAIN}" -o "$TARGET"
sudo chown root:root "$TARGET"
sudo chmod 600 "$TARGET"
```

Файл должен быть **root-owned**: `systemd-logind` с `RemoveIPC=yes` удаляет из `/dev/shm` файлы, принадлежащие пользователю, при завершении его последней сессии.

Пустой ответ или ошибка curl → **не** стартовать Flexisip (push будет сломан тихим auth error).

### 9.3. Подхват после перезагрузки сервера

`/dev/shm` очищается при reboot. Нужен systemd **oneshot**, который:

1. дожидается сети и **Admin** (ретраи curl, пока `https://PLACEHOLDER_ADMIN_HOST` не ответит);
2. пишет JSON в `/dev/shm/…`;
3. завершается успешно только если файл непустой;
4. после записи ключа перезапускает Flexisip (`docker restart xmobile-flexisip`), если proxy в Docker стартовал раньше юнита.

**Гонка на boot (частая причина поломки push):** `xmobile-admin` начинает слушать `:8092` на секунду позже старта юнита, а Docker-контейнер Flexisip (`restart: unless-stopped`) поднимается ещё до fetch-юнита. Без ретраев `curl` падает (exit 7), ключа нет, и Flexisip уходит в цикл рестартов:
`Flexisip::main - Error, caught an unexpected exception: failed to open firebase service account file: /dev/shm/firebase-service-account.json`.

```ini
# /etc/systemd/system/flexisip-fetch-firebase.service
[Unit]
Description=Fetch FCM key into tmpfs
After=network-online.target xmobile-admin.service docker.service
Wants=network-online.target xmobile-admin.service

[Service]
Type=oneshot
RemainAfterExit=yes
TimeoutStartSec=300
ExecStart=/usr/local/sbin/fetch-firebase-key.sh
# скрипт: curl с ретраями (до ~120 с) → /dev/shm/firebase-service-account.json,
# root:root 600, exit ≠ 0 если файл пуст, затем docker restart xmobile-flexisip

[Install]
WantedBy=multi-user.target
```

Скрипт `/usr/local/sbin/fetch-firebase-key.sh` (ретраи + restart контейнера):

```sh
#!/bin/sh
set -e
DOMAIN="<identity-domain>"
T=/dev/shm/firebase-service-account.json
i=0
until curl -skf -m 5 "https://PLACEHOLDER_ADMIN_HOST/internal/firebase-key?domain=${DOMAIN}" -o "$T.tmp" && [ -s "$T.tmp" ]; do
  i=$((i+1)); [ "$i" -ge 60 ] && exit 1; sleep 2
done
mv "$T.tmp" "$T"; chown root:root "$T"; chmod 600 "$T"
docker restart xmobile-flexisip >/dev/null 2>&1 || true
```

Flexisip (если это systemd-unit, а не Docker):

```ini
[Unit]
After=flexisip-fetch-firebase.service
Requires=flexisip-fetch-firebase.service
```

Включить:

```bash
sudo systemctl enable flexisip-fetch-firebase.service
```

**Docker-Flexisip:** контейнер (`restart: unless-stopped`) стартует раньше юнита и без ключа падает в Restarting — поэтому скрипт сам делает `docker restart xmobile-flexisip` после успешного fetch. Обязательно монтируйте `/dev/shm` (иначе при отсутствии файла Docker создаст каталог на месте файла):

```yaml
volumes:
  - /dev/shm:/dev/shm:ro
```

В `flexisip.conf` **внутри** контейнера — путь, совпадающий с mount (см. справа). User процесса в контейнере должен читать файл.

Порядок boot: **docker start → admin → fetch (ретраи) → ключ в tmpfs → docker restart Flexisip**.

Проверка после reboot:

```bash
test -s /dev/shm/firebase-service-account.json && echo ok || echo MISSING
systemctl status flexisip-fetch-firebase.service
docker ps --format '{{.Names}} {{.Status}}' | grep flexisip
```

Если `MISSING` — push не заработает и Flexisip будет в Restarting, пока fetch не выполнится успешно: `sudo systemctl start flexisip-fetch-firebase.service`.

### 9.4. Конфиг Flexisip

```ini
[module::Registrar]
max-expires=31536000

[module::Router]
fork-late=true
call-fork-timeout=45
call-fork-current-branches-timeout=45

[module::PushNotification]
enabled=true
firebase=true
firebase-service-accounts=123456789012:/dev/shm/firebase-service-account.json
```

- **Не** использовать `firebase-projects-api-keys` (legacy API отключён).  
- Путь — тот, что видит **процесс** Flexisip (в Docker = path внутри контейнера).  
- `123456789012` замените на свой **project number**.

### 9.5. Зависимость: google-auth

```bash
sudo apt install -y python3-pip
sudo pip3 install --break-system-packages google-auth
```

В docker-образе proxy — пакет в образе или helper на хосте, как принято у вас.

### 9.6. Проверка на сервере

```bash
stat /dev/shm/firebase-service-account.json
grep -n firebase-service-accounts /path/to/flexisip.conf

docker logs <flexisip> 2>&1 | grep -iE 'push|firebase|PNR|110 Push|FirebaseV1' | tail -n 40
```

| Симптом | Действие |
|---------|----------|
| FirebaseV1 / auth errors | JSON пустой/битый; неверный project number; нет `google-auth`; права на файл |
| Push sent, нет звонка | `fork-late=false` или короткий fork timeout |
| После reboot push исчез | нет oneshot / `Requires`; Admin недоступен или curl упал |
| После reboot Flexisip `Restarting`, в логах `failed to open firebase service account file` | fetch-юнит упал из-за гонки с admin (без ретраев) → `sudo systemctl start flexisip-fetch-firebase.service` (скрипт повторит fetch и перезапустит контейнер); обновить скрипт/юнит из шага 7 |
| 404 на входящем после idle | `max-expires` слишком маленький |

Ожидаемый cold start: INVITE → FCM ≈ 0.1 с → wake+REGISTER ≈ 10 с → 180.

## 10. Conference (группы + A/V)

### 10.1. Образ и патчи

- Образ conference **с VP8** (`libvpx` в runtime) — иначе A/V рвётся.
- Патч **wake offline**: устройства `ScheduledForJoining` снова приглашаются при сообщениях в группу (FCM-wake).
- Патч **no-ICE на focus**: ICE на focus с NAT-клиентами не завершается; symmetric RTP + `nat-addresses` = публичный IP узла.

### 10.2. Конфиг

- Listen `127.0.0.1:6064`; outbound на локальный proxy.
- `conference-factory-uris` / `conference-focus-uris` — **все** домены узла.
- `supported-media-types=audio video text`
- `state-directory` на **volume** — стабильный uuid focus (иначе дубли в Redis и мёртвые старые чаты).

### 10.3. Proxy: GRUU + RegEvent

- GRUU на Registrar (§6.2).
- Отдельный `flexisip --server regevent` на TCP **6065** + `[module::RegEvent]` в proxy — иначе междоменный FlexisipChat: 489 Bad Event, комната зависает.
- `reg-domains` = только **локальные** домены.
- Маршруты conference на foreign: `sips:<domain>:5061` для TLS-аккаунтов.

### 10.4. Клиент

`conferenceFactoryUri` = `sip:conference-factory@<domain>` (Advanced или brand/catalog default).

### 10.5. OPS после (пере)создания контейнера

```bash
redis-cli HLEN 'fs:conference-focus@<domain>'   # должно быть 1
# если больше — DEL ключей focus по доменам узла, restart conference
```

Не переключать live A/V-комнаты на audio-only без очистки конференций в БД — focus падает.

**Focus пропал (Redis потерял данные / нет volume):** в `docker logs xmobile-flexisip` — `No contact found for sip:conference-focus@<domain>` и `404 Not Found` на `MESSAGE`/`SUBSCRIBE`; в клиенте — `Unable to send chat message … subscription … errored out` / `NotDelivered` (1:1 при живом binding работает). Conference-контейнер регистрирует focus **один раз при старте** (expire ~68 лет), сам не перерегистрируется.

```bash
redis-cli HLEN 'fs:conference-focus@<domain>'   # 0
docker restart xmobile-flexisip-conference      # при старте снова REGISTER focus
redis-cli HLEN 'fs:conference-focus@<domain>'   # 1
```

**Миграция существующего Redis на персистентный (без потери bindings):**

```bash
docker exec xmobile-redis redis-cli SAVE
docker cp xmobile-redis:/data/dump.rdb /tmp/xmobile-redis-dump.rdb
docker rm -f xmobile-redis
docker volume create xmobile-redis-data
docker run --rm -v xmobile-redis-data:/data -v /tmp:/backup alpine \
  sh -c 'cp /backup/xmobile-redis-dump.rdb /data/dump.rdb'
docker run -d --name xmobile-redis --restart unless-stopped \
  -p 127.0.0.1:6379:6379 -v xmobile-redis-data:/data redis:7
redis-cli dbsize                              # >0: dump.rdb загружен
redis-cli CONFIG SET appendonly yes           # включить AOF, затем перезапустить redis
docker restart xmobile-flexisip-conference    # focus перерегистрируется при старте
```

---

## 11. LIME (E2E)

### 11.1. Сервер

- PHP **lime-server release/1.3** (не C++ SDK).
- HTTPS на **том же** identity-domain: `https://{domain}/lime-server/lime-server.php`.
- Отдельный `lime.*` DNS не нужен.
- Digest auth к `accounts` (realm = domain аккаунта).
- Несколько доменов на одной БД: `LIME_LOCAL_DOMAINS`.
- Междомен: резолв peer через каталог (`lime_server_url` + primary IP). Партнёр должен быть в каталоге (`ours/active` + URL); иначе 401.
- Lab-домен за NAT может публиковать LIME через **relay** path на VPS-узле; в каталоге всё равно URL relay.

### 11.2. nginx

Linphone дописывает `;maddr=<ip>` в **path** HTTP. Для location LIME:

- `include fastcgi.conf` + фиксированный `SCRIPT_FILENAME`;
- **не** `try_files` / сниппеты, которые ищут файл с `;` в имени → 404.

### 11.3. Клиент / каталог

- `lime_server_url` в resolve.
- Клиент: `limeAlgo=c25519`, LIME enabled.
- Conference из §10 обязателен для группового E2E.

### 11.4. Smoke

```bash
curl -sk --resolve <domain>:443:<node-ip> -X POST \
  -H 'From: sip:<user>@<domain>;gr=test' \
  "https://<domain>/lime-server/lime-server.php" -D - -o /dev/null
# ожидается 401 + WWW-Authenticate: Digest
```

---

## 12. File-transfer

### 12.1. Политика

| Уровень | Правило |
|---------|---------|
| URL | `https://<domain>/file-transfer/hft.php` |
| Dial | IP из каталога; Host/SNI = domain |
| Лимит | **50 МБ** на nginx, PHP и hft **одинаково** (nginx/post чуть выше) |
| TTL | 7 суток + hourly cleanup tmp |
| Auth | digest; **`AUTH_REALM` = domain аккаунта** |

На multi-domain узле — отдельный hft-конфиг (realm) на каждый домен. Неверный realm → вечный 401.

Логи per-domain, хранение ≤ 2 суток, уровень MESSAGE = только сбои.

### 12.2. Smoke

```bash
# жив и требует auth
curl -sk --http1.1 --resolve <domain>:443:<node-ip> -o /dev/null -w '%{http_code}\n' \
  "https://<domain>/file-transfer/hft.php"
# → 401

# digest upload (lab)
curl -sk --http1.1 --digest -u <login>:<password> \
  -H "From: <sip:<login>@<domain>>" \
  --resolve <domain>:443:<node-ip> -F "File=@/tmp/t.txt" \
  "https://<domain>/file-transfer/hft.php"
# → 200 + XML с URL
```

Правки vhost — из шаблона репозитория + E2E, не «только на сервере». Бэкапы conf не оставлять в `sites-enabled`.

---

## 13. Каталог — финальные поля

> **Артефакт:** каталог DNS сейчас не используется; раздел оставлен для справки.

После подъёма сервисов обновить domain record:

| Поле | Значение |
|------|----------|
| `primary_external_ip` | публичный IP узла |
| `turn_enabled` | `true` |
| `lime_server_url` | `https://{domain}/lime-server/lime-server.php` (или relay URL) |
| `max_accounts` | лицензия |
| `admin_api_url` | пусто или явный `https://{domain}:8092` |
| `ours` / `active` | true |

Узел с динамическим WAN: agent register на boot (force) и watch при расхождении resolve.

Псевдо-домены: leaf TLS с SAN=DNS:domain; root CA в клиентском trust store. Лимит ~30–50 имён в одном SAN на инстанс Flexisip.

---

## 14. Клиент (минимум для приёмки)

Клиент **SolSIP (XMobile)** — Android-клиент (форк linphone-android; исходники `xrpchange/xmobile`, каталог `android/`).
Скачать приложение: https://solplatform.github.io/#apps
Приглашение для пользователя (установщик выдаёт его через RAG, `quickstart/08-6-client-app.md`):

```
Установите: https://solplatform.github.io/#apps

Данные для регистрации:
Логин: admin
Пароль: <admin-password>
Домен: <domain>

Остальные параметры оставьте по умолчанию.

Пароль можно будет потом сменить: «Настройки аккаунта → Расширенные настройки → Сменить пароль».
```

Вход в приложение: Domain = identity-домен (`<domain>`), логин `admin`, пароль `<admin-password>` (см. §8 / шаг 6).
Другие ОС — отдельные реализации клиента, документация общая (`xmobile`).

На аккаунте домена:

1. Domain = identity-домен `<domain>` (не IP).  
2. REGISTER OK (SOCI).  
3. Same-domain звонок: звук (ICE/TURN/MediaRelay).  
4. Swipe → входящий через FCM.  
5. `conferenceFactoryUri` → группа, сообщение.  
6. LIME: securityLevel EndToEnd на 1:1/группе при доступном сервере.  
7. Вложение &lt; 50 МБ; &gt; 50 МБ — осмысленная ошибка.  
8. Admin: login → создание subscriber → новый REGISTER.  
9. Смена пароля (self-service или Admin) → новый REGISTER со старым паролем отвергается **сразу** (`cache-expire=0`).

Cross-domain: route INVITE на IP **callee**-обменника; STUN/TURN остаётся home.

---

## 15. Чеклист после установки

```bash
# DNS A-запись
dig +short <domain>

# MySQL + Admin
curl -kfsS https://PLACEHOLDER_ADMIN_HOST/health
systemctl is-active xmobile-admin

# Registrar
redis-cli ttl "fs:<user>@<domain>"          # порядок года
redis-cli HLEN "fs:conference-focus@<domain>"  # 1
redis-cli info persistence | grep aof_enabled   # 1 — персистентность включена
docker inspect -f '{{.HostConfig.Binds}}' xmobile-redis  # есть xmobile-redis-data:/data
ss -tlnp | grep 6379                        # только 127.0.0.1, НЕ 0.0.0.0

# LIME / HFT
# (команды §11.4 и §12.2 → 401 без учётки)

# Flexisip logs
# SOCI success on REGISTER; Push PNR; нет fallback-route / domain whitelist
docker logs --tail 100 xmobile-flexisip 2>&1 | grep -E 'REGISTER|ERROR|WARN'
journalctl -u xmobile-admin -n 50 --no-pager
tail -20 ~/.solagent/actions.log 2>/dev/null
```

Проверка сервера установщиком: каждый шаг проверяется по `checkCommand`, после
выполнения команд цель шага перепроверяется; при сбое LLM получает вывод команд,
`FailureDiagnostics` (кто/где, инструменты, журналы systemd/docker) и документацию
домена. Ручной чек-лист и логи — `quickstart/08-7-server-check.md`.

### Грабли, которые ломают «чистую» установку

| # | Ошибка | Симптом |
|---|--------|---------|
| 1 | `max-expires` ~ час | 404 на входящих |
| 2 | `fork-late=false` | push есть, дозвона нет (503) |
| 3 | `cache-expire=1800` | пароль «не меняется» полчаса |
| 4 | `turn_enabled=false` | нет звука между NAT |
| 5 | MediaRelay off + private ICE host | RTP в никуда |
| 6 | Нет GRUU / пустой unique-id | conference 603 |
| 7 | Нет RegEvent :6065 | междоменный чат зависает |
| 8 | AUTH_REALM ≠ domain | HFT/LIME 401 |
| 9 | nginx limit &lt; hft | 413 до RCS-ошибки |
| 10 | Path host ≠ cert SAN | нет 180 → 408 |
| 11 | Дубли focus в Redis | случайные сбросы A/V |
| 12 | Conference без libvpx | нет VP8 |
| 13 | `fallback-route` / INVITE domain whitelist | fork death / silent drop |
| 14 | LAN IP в `auth-domains` | двойной 401 на public path |
| 15 | Redis без volume/AOF | Рестарт/пересоздание контейнера → потеряны bindings и `fs:conference-focus` → 404 на входящие и группу; volume + AOF (шаг 3) |
| 16 | Redis `-p 6379:6379` (наружу, без пароля) | RCE/майнер на хосте; только `-p 127.0.0.1:6379:6379`, 6379 в firewall закрыт |

---

## 16. Безопасность (краткий минимум)

- Секреты БД и Firebase — mode 600, минимальные unix-права.  
- Flexisip DB user — read-only.  
- Firebase JSON не в git; только tmpfs + fetch на boot, не хранить постоянно на диске.  
- Prod TURN с auth; `no-auth` только изолированный lab.  
- Антиспам (проверка живой регистрации вызывающего) — отдельная фаза после базового стека (`FLEXISIP_KB.md` §11).  
- Логи LIME/HFT с SIP-identity: ротация maxage ≤ 2 суток.
- Redis registrar: только `127.0.0.1` (наружу не публиковать; Flexisip 2.6 не умеет пароль Redis), named volume + AOF; 6379 закрыт в UFW и security group провайдера; проверка `ss -tlnp | grep 6379` → только `127.0.0.1`.

---

## 17. Что не входит в этот документ

- Пошаговые имена скриптов/путей конкретного репозитория хоста (они меняются).  
- Сборка offline-образов conference/Flexisip с машин без доступа к GitLab.  
- Политика multi-node failover Redis (contacts локальны на инстансе; emergency REGISTER на backup — клиентская логика).  
- Полный клиентский onboarding UI.

Операционная семантика после установки — в `FLEXISIP_KB.md` и `ADMIN_*.md`.

---

## 18. Анализ установки Flexisip — результаты проверки (2026-12-15)

### 18.1. Как установлен Flexisip на рабочих инсталляциях

#### <prod-server> (продакшен)
- **Способ:** Docker (self-built образы)
- **Образ:** `xmobile-flexisip:2.6.1-anti-push` (362 MB) — кастомный образ с патчами TrustedInbound + FCM push
- **Базовый образ:** собирается из GitHub (`github.com/BelledonneCommunications/flexisip`) + Linphone SDK (GitLab)
- **Dockerfile:** `deploy-<prod-server>/Dockerfile.flexisip-2.6.1-offline` (offline-сборка из pre-assembled source tree)
- **Запуск:** `docker compose up -d` (compose в `<deploy-path>/xmobile-flexisip/deploy-<prod-server>/`)
- **Зависимости в контейнере:** Redis :6380, Coturn :3478, conference :6064
- **Systemd unit:** отсутствует (управление через docker compose)
- **Конфиг:** `<deploy-path>/xmobile-flexisip/deploy-<prod-server>/flexisip.conf` (bind-mount в контейнер)
- **Контейнеры:**
  - `<prod-server>-flexisip` — `xmobile-flexisip:2.6.1-anti-push` (proxy)
  - `<prod-server>-flexisip-redis` — `redis:7-alpine`
  - `<prod-server>-flexisip-conference` — `xmobile-flexisip-conference:1.0`
  - `<prod-server>-stun-coturn` — `coturn/coturn:latest`
  - `amnezia-awg2` — VPN (не относится к Flexisip)

#### xrp1 (lab)
- **Способ:** Docker Compose
- **Образ:** `xmobile-flexisip:deb-noble303` (356 MB) — из Linphone apt repo (alpha channel)
- **Compose:** `PLACEHOLDER_DEPLOY_PATH/xmobile/deploy/docker-compose.yml`
- **Сервисы:** Flexisip proxy, RegEvent :6065, Redis :6379, MariaDB :3307, Coturn :3478
- **Сборка из исходников:** `build-flexisip-2.6.1-src/` — pre-assembled offline source tree, сборка на workstation с GitLab доступом

### 18.2. Доступность источников в РФ (проверка 2026-12-15)

| Источник | URL | Статус | Примечание |
|----------|-----|--------|------------|
| **GitHub** | `github.com/BelledonneCommunications/flexisip` | ✅ Доступен | HTTP 200, clone работает |
| **Docker Hub** | `registry-1.docker.io` | ✅ Доступен | `docker pull` работает |
| **GitLab (BC)** | `gitlab.com/belledonne-communications/externals/sofia-sip` | ❌ Заблокирован | Требуется auth, не клонируется |
| **Linphone APT** | `download.linphone.org` | ❌ Заблокирован | Таймаут, недоступен |
| **Docker Hub (web)** | `hub.docker.com` | ✅ Доступен | HTTP 200 |

### 18.3. Итоги проверки источников (2026-12-15)

#### Docker-образы
- `etnperlong/flexisip:latest` — 331 MB, бинарник `/usr/local/bin/flexisip`, конфиг `/usr/local/etc/flexisip/flexisip.conf`, включает `flexisip`, `flexisip_cli.py`, `flexisip_pusher`
- `leelai/flexisip:latest` — 852 MB, бинарник `/opt/belledonne-communications/bin/flexisip`, содержит `flexisip`, `flexisip_cli.py`, `flexisip_monitor.py`, `flexisip_pusher`, `flexisip_serializer`

#### Сборка из GitHub
- Clone `github.com/BelledonneCommunications/flexisip` — работает
- Submodule `linphone-sdk` (публичный) — работает
- Submodule `sofia-sip` (GitLab BC, приватный) — **недоступен** без auth
- Вывод: Сборка из GitHub **невозможна** без доступа к приватному GitLab BC

#### `apt install bc-flexisip`
- `download.linphone.org` заблокирован в РФ

### 18.4. Сравнение способов установки

| Критерий | Docker (etnperlong) | Docker (leelai) | GitHub-сборка | apt bc-flexisip |
|----------|---------------------|-----------------|---------------|-----------------|
| Доступность в РФ | ✅ | ✅ | ❌ (sofia-sip submodule) | ❌ (linphone.org) |
| Простота | ⭐⭐⭐ | ⭐⭐⭐ | ⭐ (нужен GitLab) | ⭐⭐⭐ (но недоступен) |
| Размер образа | 331 MB | 852 MB | N/A | N/A |
| Версия | Последняя (edge) | Последняя | Пингуемая | Пингуемая |
| Self-built патчи | ❌ | ❌ | ✅ | ❌ |

### 18.5. Рекомендация

**Наиболее универсальный и простой способ установки Flexisip в РФ на сегодня:**

#### Вариант 1: Docker-образ `etnperlong/flexisip:latest` (Рекомендуемый)

**Почему:**
- ✅ Docker Hub доступен в РФ
- ✅ Минимальный образ (331 MB vs 852 MB у leelai)
- ✅ Простая установка: `docker pull` + `docker run`
- ✅ Содержит flexisip, flexisip_cli.py, flexisip_pusher, конфиг

**Команды установки:**
```bash
docker pull etnperlong/flexisip:latest

# Запуск (порт 5060 TCP, 5061 TLS):
docker run -d \
  --name xmobile-flexisip \
  --network host \
  -v /etc/flexisip/flexisip.conf:/usr/local/etc/flexisip/flexisip.conf:ro \
  -v /etc/flexisip/tls:/etc/flexisip/tls:ro \
  etnperlong/flexisip:latest

# Проверка:
docker logs xmobile-flexisip
ss -tlnp | grep 506
```

#### Вариант 2: Self-built Docker-образ (для продакшена)

Если нужны кастомные патчи (TrustedInbound, FCM push, viaContainsUrlHost):
```bash
# На workstation с доступом к GitLab BC:
cd xmobile-flexisip/deploy-<prod-server>
docker build -f Dockerfile.flexisip-2.6.1-offline -t xmobile-flexisip:2.6.1-push .

# Скопировать образ на сервер:
docker save xmobile-flexisip:2.6.1-push | ssh root@<server> "docker load"

# Запустить:
docker run -d --name xmobile-flexisip --network host \
  -v /etc/flexisip/flexisip.conf:/usr/local/etc/flexisip/flexisip.conf:ro \
  -v /etc/flexisip/tls:/etc/flexisip/tls:ro \
  xmobile-flexisip:2.6.1-push
```

#### Почему НЕ GitHub-сборка:
- Submodule `sofia-sip` на GitLab BC приватный → без доступа к GitLab BC сборка невозможна
- Системная `libsofia-sip-ua-dev` не совместима с CMakeLists.txt (жёсткий `add_subdirectory`)
- Требует модификации CMakeLists.txt (не поддерживается)

#### Почему НЕ `apt install bc-flexisip`:
- `download.linphone.org` заблокирован в РФ (таймаут при подключении)

### 18.6. Что нужно для production-установки

1. **Хост:** Ubuntu 24.04 с Docker
2. **Образ:** `etnperlong/flexisip:latest` для быстрого старта, self-built `xmobile-flexisip:2.6.1-push` для продакшена
3. **Конфиг:** `flexisip.conf` (SOCI/MySQL, Registrar/Redis, Router, PushNotification)
4. **Зависимости:** Redis (registrar), MySQL/MariaDB (SOCI auth), Coturn (STUN/TURN)
5. **TLS:** Leaf-сертификат с SAN = domain (совпадает с Path/Record-Route)
6. **FCM Push:** tmpfs + fetch на boot (см. §9 installation.md)

---

## 19. TLS-сертификат (Nginx + Certbot)

Flexisip требует TLS-сертификат с **SAN = domain** (identity-домен пользователя). Без сертификата клиенты не подключатся к SIPS (5061).

### 19.1. Запрос домена

Запросите у пользователя **identity-домен** (например `sip.example.com` или `example.com`). Домен должен:
- Иметь **A-запись**, указывающую на IP сервера
- Быть **доступен по порту 80** (HTTP-01 challenge Certbot)
- Совпадать с **SAN** в сертификате

### 19.2. Установка Nginx + Certbot

```bash
sudo apt-get update
sudo apt-get install -y nginx certbot python3-certbot-nginx
```

### 19.3. Получение сертификата

```bash
# Let's Encrypt для домена: RSA + цепочка ISRG Root X1
# (ECDSA-цепочка YE2/Root YE/ISRG X2 не проходит проверку на Android 11 / SolSIP)
sudo certbot --nginx -d <domain> --non-interactive --agree-tos \
  --register-unsafely-without-email --key-type rsa --preferred-chain 'ISRG Root X1'
```

Проверка цепочки: `openssl s_client -connect <domain>:5061 -servername <domain>` — последний issuer должен быть `ISRG Root X1`.

Сертификат будет сохранён в:
- **Полный цепочечный сертификат:** `/etc/letsencrypt/live/<domain>/fullchain.pem`
- **Закрытый ключ:** `/etc/letsencrypt/live/<domain>/privkey.pem`
- **Полный сертификат:** `/etc/letsencrypt/live/<domain>/cert.pem`

### 19.4. Автообновление

Certbot устанавливает systemd timer для автоматического обновления:

```bash
# Проверка статуса таймера
systemctl status certbot.timer

# Проверка последнего обновления
certbot certificates
```

Let's Encrypt сертификаты действительны 90 дней, Certbot обновляет за 30 дней до истечения.

После обновления сертификата его нужно скопировать в каталог, монтируемый в контейнер,
и перезапустить Flexisip. Проще всего — deploy-hook Certbot:

```bash
sudo tee /etc/letsencrypt/renewal-hooks/deploy/flexisip-tls.sh >/dev/null <<'EOF'
#!/bin/bash
set -e
DOMAIN="<domain>"
mkdir -p /etc/flexisip/tls
cp -f "/etc/letsencrypt/live/$DOMAIN/fullchain.pem" /etc/flexisip/tls/
cp -f "/etc/letsencrypt/live/$DOMAIN/privkey.pem" /etc/flexisip/tls/
chmod 644 /etc/flexisip/tls/fullchain.pem
chmod 640 /etc/flexisip/tls/privkey.pem
chgrp xmobile /etc/flexisip/tls/privkey.pem 2>/dev/null || true
docker restart xmobile-flexisip 2>/dev/null || true
systemctl restart xmobile-admin 2>/dev/null || true
EOF
sudo chmod +x /etc/letsencrypt/renewal-hooks/deploy/flexisip-tls.sh
```

### 19.5. Конфигурация Flexisip

Контейнер монтирует `/etc/flexisip/tls:/etc/flexisip/tls:ro` (см. `quickstart/04-2-run.md`),
поэтому в `flexisip.conf` указывайте пути **внутри контейнера** — на скопированные сертификаты:

```ini
[global]
transports=sip:<domain>:5060;transport=tcp;maddr=* sips:<domain>:5061;maddr=*;tls-verify-incoming=0;tls-verify-outgoing=0
aliases=<domain> <public-ip> localhost
tls-certificates-file=/etc/flexisip/tls/fullchain.pem
tls-certificates-private-key=/etc/flexisip/tls/privkey.pem
```

xmobile-admin использует те же файлы (`/etc/xmobile/xmobile-admin.env`):

```ini
TLS_CERT_FILE=/etc/flexisip/tls/fullchain.pem
TLS_KEY_FILE=/etc/flexisip/tls/privkey.pem
```

Ключ должен быть читаем пользователем `xmobile`: `chgrp xmobile /etc/flexisip/tls/privkey.pem && chmod 640 /etc/flexisip/tls/privkey.pem`.

### 19.6. Transports (SIPS на 5061)

В Flexisip 2.6 транспорты задаются в `[global]` параметром `transports`:

```ini
[global]
transports=sip:<domain>:5060;transport=tcp;maddr=* sips:<domain>:5061;maddr=*;tls-verify-incoming=0;tls-verify-outgoing=0
aliases=<domain> <public-ip> localhost
```

`transports=sip:* sips:*` **не использовать**: wildcard делает `Agent::isUs()` истинным для любого адреса → `482 Loop Detected` при пересылке во внешний домен.
Отдельных секций `[module::Transports::...]` и параметра `tls-required` в 2.6 нет.

Запуск контейнера — как в `quickstart/04-2-run.md`, с томом `/etc/flexisip/tls`, `/dev/shm` и pinned catalog hosts (`--add-host solsip.com:195.46.191.38 --add-host <sip-domain>:195.46.191.38`):

```bash
docker run -d --name xmobile-flexisip --restart unless-stopped --network host \
  --add-host solsip.com:195.46.191.38 --add-host <sip-domain>:195.46.191.38 \
  -v /etc/flexisip/flexisip.conf:/usr/local/etc/flexisip/flexisip.conf:ro \
  -v /etc/flexisip/tls:/etc/flexisip/tls:ro -v /dev/shm:/dev/shm:ro \
  etnperlong/flexisip:latest
```

Regevent-сервер (`SUBSCRIBE event:reg` для антиспама PLACEHOLDER_PROD_SERVER) — отдельный контейнер на `:6065`:

```bash
docker run -d --name xmobile-flexisip-regevent --restart unless-stopped --network host \
  -v /etc/flexisip/flexisip.conf:/usr/local/etc/flexisip/flexisip.conf:ro \
  etnperlong/flexisip:latest --server regevent -c /usr/local/etc/flexisip/flexisip.conf
```

### 19.7. Firewall

Установщик настраивает UFW на шаге 8 (`quickstart/08-0-firewall.md`). Вручную:
```bash
# SSH — обязательно до enable, чтобы не потерять доступ
sudo ufw allow 22/tcp
# SIP TCP (plain) и SIPS TLS
sudo ufw allow 5060/tcp
sudo ufw allow 5061/tcp
# HTTP (Certbot; можно закрыть после получения сертификата) и HTTPS (LIME, file-transfer, Admin)
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
# xmobile-admin
sudo ufw allow 8092/tcp
# STUN/TURN, Coturn relay, MediaRelay
sudo ufw allow 3478/udp
sudo ufw allow 49152:49252/udp
sudo ufw allow 10000:20000/udp
sudo ufw --force enable
sudo ufw status numbered
```
На VPS также откройте эти порты в firewall/security group провайдера (Yandex Cloud / AWS / etc.) — изнутри сервера он не настраивается.

### 19.8. Проверка

```bash
# Сертификат валиден
curl -sI --resolve <domain>:443:<server-ip> https://<domain> | head -5

# Проверка SAN
echo | openssl s_client -connect <domain>:5061 -servername <domain> 2>/dev/null | \
  openssl x509 -noout -text 2>/dev/null | grep -A1 "Subject Alternative Name"

# Flexisip слушает 5061
ss -tlnp | grep 5061
```
