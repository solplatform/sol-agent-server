# XMobile exchange node — installation

Полная установка **обменника**: Flexisip (SIP/IM), Redis registrar, Coturn, MediaRelay, Push (FCM), flexisip-conference (группы + A/V), LIME (E2E), HTTP file-transfer, xmobile-admin (абоненты/квоты/geo).

Целевая среда продукта: **VPS/хостинг с публичным IP**. Узел за домашним NAT/DMZ — только lab; отличия отмечены отдельно.

Связанные KB: `FLEXISIP_KB.md`, `ADMIN_MODEL.md`, `ADMIN_API.md`, `ADMIN_GEO.md`, `ADMIN_OPS.md`.

---

## 0. Что должно получиться

На одном обменнике (минимум):

| Компонент | Назначение |
|-----------|------------|
| Flexisip proxy | REGISTER, INVITE, MESSAGE, federation hooks |
| Redis | Registrar bindings (+ push metadata) |
| MySQL/MariaDB `xmobile_sip` | Аккаунты, HA1, дерево админов |
| xmobile-admin `:8092` | CRUD абонентов, квоты, **Sypex Geo** (IP→город для рекламы), proxy firebase-key |
| Coturn | STUN/TURN UDP 3478 + relay |
| MediaRelay (в Flexisip) | SDP masquerading / RTP relay |
| Push module | FCM HTTP v1 |
| flexisip-conference | Групповые чаты, factory/focus, A/V |
| RegEvent | RFC 3680 для междоменного FlexisipChat |
| lime-server (HTTPS) | X3DH keys, E2E IM |
| HTTP file-transfer | Вложения в чатах (digest, лимит 50 МБ) |
| Каталог DNS | Resolve IP, `lime_server_url`, `turn_enabled`, `max_accounts` |

Клиент ходит на **имя домена** (identity); TCP dial — на `primary_external_ip` из каталога. Identity ≠ route.

---

## 1. Требования

### 1.1. Сервер

- Linux **amd64**
- Публичный маршрутизируемый IPv4 (VPS) **или** lab: WAN + DNAT/DMZ на хост
- Docker (Flexisip, Redis, Coturn, conference — типичный путь lab/prod-образов)
- MySQL/MariaDB (host или контейнер)
- nginx + PHP-FPM (LIME + file-transfer)
- systemd
- Python3 + `google-auth` (OAuth FCM v1 на хосте Flexisip)

### 1.2. Порты (firewall / DNAT)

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

### 1.3. Домен и каталог

- Домен(ы) identity заведены в каталоге (`ours:true`, `active:true`).
- В resolve должны быть (по мере готовности): `primary_external_ip`, `turn_enabled=true`, `lime_server_url`, при необходимости `admin_api_url` (пусто → клиент сам `https://{domain}:8092`).
- `max_accounts` — лицензионный потолок; Admin читает его через account-quota API каталога.

### 1.4. Секреты (заранее)

- Root/пароли MySQL; пользователь `flexisip` (SELECT only) и app-user Admin.
- Firebase project: `google-services.json` в клиенте; service account JSON для сервера.
- Access hash / URL каталога — **один** register-env на узел (Flexisip agent + Admin), не дублировать hash в admin-env.
- TLS: leaf с **DNS SAN = domain** (каталожный CA для псевдо-доменов или LE для «настоящих» — по политике узла). IP в сертификат **не** писать.

---

## 2. Порядок работ (рекомендуемый)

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

## 3. MySQL — абоненты

### 3.1. Схема

БД `xmobile_sip` (utf8mb4). Таблицы:

- **`accounts`** — `login`+`domain` unique; `password` (HA1/CLRTXT); `algorithm`; `role` subscriber|admin; `owner_id`; флаги `can_create_admins` / `can_grant_admin_create`; `subscriber_quota`; `comment`; `activated`; `deleted_at`
- **`admin_sessions`** — token, account_id, expires_at

Полная семантика ролей/квот: `ADMIN_MODEL.md`.

### 3.2. Пользователи БД

| User | Права |
|------|--------|
| app (Admin) | DML на `xmobile_sip.*` |
| `flexisip` | **только SELECT** на `accounts` |

### 3.3. Seed

Первый root-admin и тестовые subscriber создаются SQL или через Admin после его запуска.  
HA1 для MD5: `MD5(login:domain:password)` — отдельно на каждый identity-domain (если один логин на нескольких доменах — несколько строк).

Lab-only строки с domain=IP/alias — не продуктовый путь; в проде domain = имя из каталога.

---

## 4. Flexisip proxy

### 4.1. Authentication (SOCI)

```ini
[module::Authentication]
db-implementation=soci
soci-backend=mysql
soci-connection-string=db=xmobile_sip user=flexisip password='…' host=… port=…
soci-password-request=SELECT password, algorithm FROM accounts WHERE login = :id AND domain = :domain AND activated = 1 AND deleted_at IS NULL
# realm пустой → challenge = From-domain
cache-expire=0
# lab: digest только на REGISTER; prod-политика фильтров — отдельно
filter=request.method == 'REGISTER'
```

`cache-expire=0` обязателен: иначе смена пароля через Admin/self-service до ~30 мин выглядит «сломанной».

### 4.2. Registrar (Redis)

```ini
[module::Registrar]
db-implementation=redis
# redis-server=…
max-expires=31536000
min-expires=60
max-contacts-by-aor=1
enable-gruu=true
unique-id-parameters=+sip.instance
```

В `[global]`: **стабильный** `unique-id` (16 hex). Иначе pub-GRUU пустой → conference 603 Decline.

### 4.3. Router / Push-ready

```ini
[module::Router]
fork-late=true
parent-domain-fallback=false
call-fork-timeout=45
call-fork-current-branches-timeout=45
# НЕ задавать fallback-route
```

### 4.4. Forward (без domain whitelist)

```ini
[module::Forward]
filter=!(request.method == 'SUBSCRIBE' && request.uri.domain contains 'linphone.org')
```

`routes-config-path` — только для `conference-focus` / `conference-factory` на чужие домены (имена доменов, не IP; адреса в `/etc/hosts` контейнеров из sync каталога).

### 4.5. MediaRelay

```ini
[module::MediaRelay]
enabled=true
force-public-ip-for-sdp-masquerading=true
sdp-port-range-min=10000
sdp-port-range-max=20000
force-relay-for-non-ice-targets=true
```

### 4.6. Transports / TLS

- SIPS на 5061; для TCP на 5060 явно `transport=tcp` (голый `sip:…:5060` открывает UDP+TCP и на 2.6 ломал fork).
- Path/Record-Route advertize **DNS-имя** домена, совпадающее с SAN сертификата (не «голый» WAN IP).
- Lab за NAT: bind на LAN, в URI — публичная идентичность; hairpin на роутере даёт артефакты Contact/STUN — сигнализация через `contact-correction` + живой TLS flow.

### 4.7. Версия

Pin **Flexisip 2.6.x**. Edge 2.7 alpha в lab давал process restart на inter-domain fork.

---

## 5. Coturn

- UDP 3478 + relay-диапазон (по умолчанию ~49152–49252 → порядка 50 релэй-звонков на ноду).
- VPS: `external-ip=<public>`.
- Lab за NAT: `external-ip=<public>/<private>`.
- Lab часто `no-auth`; **продукт** — TURN REST / auth-secret, креды не в APK.
- В каталоге у **всех** рабочих доменов `turn_enabled=true` (иначе «дозвон есть, звука нет» при жёстком NAT).

Клиент: STUN host = **домен** каталога (резолв в IP); ICE on; default candidate = host (`dont_default_to_stun_candidates`); TURN = home exchange, не callee SIP route.

---

## 6. xmobile-admin

### 6.1. Бинарник и unit

- Слушает `:8092`, user `xmobile`, env-файл с `MYSQL_DSN`, путями TLS и geo.
- Подключить **тот же** register-env каталога (EnvironmentFile), без копии access hash в admin-env.
- TLS: leaf SAN=domain; права чтения cert/key у `xmobile` (лучше те же файлы, что у Flexisip).

### 6.2. Geo (Sypex) — IP → город для рекламы

Встроенная **локальная** БД на узле Admin: по IP клиента определяется страна / регион / город (и при наличии lat/lng). Нужна для **рекламных** сценариев (таргет, автозаполнение geo в UI), без внешних Geo API и без runtime-permission геолокации на телефоне.

Стек:

| Артефакт | Назначение |
|----------|------------|
| `SxGeoCity.dat` | бинарный lookup IP → город (Sypex Geo City, бесплатная база) |
| Hierarchy JSON | dropdown: страны → регионы → города (из TSV SxGeo_Info) |
| TSV (`country` / `region` / `city`) | сырьё для пересборки hierarchy |

Клиент: `GET /v1/admin/myip` → свой IP → `GET /v1/admin/geo?ip=…` → кэш в отдельных geo-prefs (TTL 24 ч). Cascade dropdown: countries → regions by id → cities by id. Подробности API: `ADMIN_GEO.md` / `ADMIN_API.md`.

**Почему Sypex:** хорошая точность РФ/СНГ, без лицензионного ключа, без исходящих запросов с телефона, без блокировок сторонних API.

#### 6.2.1. Env Admin

| Переменная | Смысл |
|------------|--------|
| `GEO_DB_PATH` | абсолютный путь к `SxGeoCity.dat` |
| `GEO_UPDATE_DIR` | каталог: `.dat`, hierarchy JSON, TSV, `update.log` |
| `SXGEO_CITY_URL` | zip city-базы (default — официальный Sypex) |
| `SXGEO_INFO_URL` | zip TSV info (default — официальный Sypex) |

Каталог geo: владелец = user процесса Admin (`xmobile`), процесс должен читать `.dat` и hierarchy при старте и после update.

#### 6.2.2. Первичная установка базы

1. Создать `GEO_UPDATE_DIR`, права на user Admin.  
2. Скачать **SxGeoCity** zip → извлечь `.dat` → атомно положить как `SxGeoCity.dat` (или имя из `GEO_DB_PATH`).  
3. Скачать **SxGeo_Info** zip → TSV в подкаталог info.  
4. Собрать hierarchy JSON утилитой builder из TSV (country / region / city).  
   - В `city.tsv` английское имя — **отдельная** колонка (не путать с русским полем).  
5. Рестарт Admin (если нет hot-reload базы) — иначе endpoints отдают пусто/503.  
6. Размер `.dat` ориентир **> ~15 MB**; маленький файл = битая/неполная база.

Без `.dat` lookup не работает; без hierarchy — пустые dropdown countries/regions/cities (lookup по IP может ещё жить).

#### 6.2.3. Обновление базы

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

#### 6.2.4. Что отдаёт API (для приёмки)

```bash
# IP глазами сервера
curl -fsS https://PLACEHOLDER_ADMIN_HOST/v1/admin/myip

# Lookup (подставить публичный IP клиента, не RFC1918)
curl -fsS "https://PLACEHOLDER_ADMIN_HOST/v1/admin/geo?ip=<public-ip>"

# Dropdown
curl -fsS https://PLACEHOLDER_ADMIN_HOST/v1/admin/geo/countries
curl -fsS "https://PLACEHOLDER_ADMIN_HOST/v1/admin/geo/regions?country_id=<id>"
curl -fsS "https://PLACEHOLDER_ADMIN_HOST/v1/admin/geo/cities?region_id=<id>"
```

Loopback и частные IP → **пустой** geo (ожидаемо). VPN/прокси-IP могут резолвиться «не туда» или в пустоту — ограничение базы, не баг Admin.

#### 6.2.5. Правила продукта (geo)

1. Только серверный Sypex — клиент **не** ходит во внешние Geo API.  
2. Не запрашивать permission геолокации у пользователя.  
3. Кэш на клиенте TTL 24 ч; сброс — только geo-prefs, **не** `pm clear` / полный clear prefs (сотрёт аккаунты и чаты).  
4. Пустой lookup — нормальный UX (поля пустые), не падать.  
5. Базу держать свежей (≤ порядка месяца).

### 6.3. Проверка Admin + Geo

```bash
curl -fsS http://PLACEHOLDER_ADMIN_HOST/health
# login → token → GET /v1/admin/me
# POST /v1/admin/subscribers — тестовый абонент

# Geo
ls -lh "$GEO_UPDATE_DIR"/SxGeoCity.dat          # размер адекватный
tail -n 20 "$GEO_UPDATE_DIR"/update.log          # последний update OK
curl -fsS "http://PLACEHOLDER_ADMIN_HOST/v1/admin/geo?ip=<public-ip>"
curl -fsS http://PLACEHOLDER_ADMIN_HOST/v1/admin/geo/countries | head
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

## 7. Push (FCM) — серверная часть

Flexisip шлёт data-message через **FCM HTTP v1**. Нужны: service account JSON (приватный ключ Google), Python `google-auth` на хосте, модуль Push в `flexisip.conf`, и чтобы JSON **существовал на диске/tmpfs до старта** Flexisip.

Клиентская сторона (APK, `pn-prid` в REGISTER) здесь не разбирается — только узел.

### 7.1. Что такое service account JSON

Это JSON ключа service account Firebase/Google Cloud (поля вроде `type`, `project_id`, `private_key`, `client_email`, …).  
**Project number** (числовой, не `project_id`) — первый сегмент в `firebase-service-accounts` (см. Firebase Console → Project settings).

Два способа положить JSON на узел:

| Способ | Когда |
|--------|--------|
| **A. Каталог → Admin → файл** | JSON хранится в каталоге; узел забирает через Admin internal API при boot |
| **B. Файл вручную** | Кладете JSON на узел сами (scp/ansible), без API |

В обоих случаях Flexisip читает **локальный путь к файлу**, не URL.

### 7.2. Куда класть файл: диск vs tmpfs

| Размещение | Путь (пример) | Переживает reboot | Риск |
|------------|---------------|-------------------|------|
| **Постоянный диск** | `/etc/flexisip/secrets/firebase-service-account.json` | да | файл с private key на диске — только root/flexisip, mode `600` |
| **tmpfs (`/dev/shm`)** | `/dev/shm/firebase-service-account.json` | **нет** | после reboot файл пустой, пока его снова не скачают |

Рекомендуемые схемы:

1. **Диск (проще ops):** один раз положить JSON, права зафиксировать, Flexisip всегда видит файл после reboot.  
2. **tmpfs + oneshot на boot (меньше следа на диске):** каждый boot — fetch с Admin/каталога в `/dev/shm`, затем старт Flexisip. Без oneshot push после reboot мёртв.

Не коммитить JSON в git. Не world-readable.

```bash
# Вариант «диск»
install -d -m 700 /etc/flexisip/secrets
# … получить JSON в этот каталог …
chown flexisip:flexisip /etc/flexisip/secrets/firebase-service-account.json   # или user процесса proxy
chmod 600 /etc/flexisip/secrets/firebase-service-account.json
```

### 7.3. Получение JSON через Admin (способ A)

Admin проксирует каталог:

`GET /internal/firebase-key?domain=<identity-domain>`  
Заголовок: `X-Access-Hash: <hash из register-env узла>`  
Успех: `200`, body = сырой JSON service account.

Зависимости на узле:

- xmobile-admin запущен, знает URL каталога и access hash (**тот же** register-env, что у агента каталога);
- в каталоге для domain загружен firebase-key;
- hash и Admin URL доступны скрипту fetch (env или `/etc/…-dns-register.env`).

Пример fetch (идея; путь/env — операторские):

```bash
DOMAIN="<identity-domain>"
TARGET="/dev/shm/firebase-service-account.json"   # или /etc/flexisip/secrets/…

# ADMIN_URL и HASH из register-env / env
curl -sf -m 10   -H "X-Access-Hash: ${HASH}"   "${ADMIN_URL}/internal/firebase-key?domain=${DOMAIN}"   -o "$TARGET"
chmod 600 "$TARGET"
# chown под user Flexisip, если процесс не root
```

Ошибки Admin: `400` нет domain; `503` нет DNS URL / каталог недоступен — Flexisip без файла push не отправит.

### 7.4. Не потерять ключ после reboot

**Схема disk:** ничего дополнительно — файл на `/etc/flexisip/secrets/…`.

**Схема tmpfs:** systemd oneshot **до** Flexisip.

```ini
# /etc/systemd/system/flexisip-fetch-firebase.service
[Unit]
Description=Fetch FCM service account into tmpfs
After=network-online.target xmobile-admin.service
Wants=network-online.target
# если Admin на том же хосте — дождаться его
After=xmobile-admin.service

[Service]
Type=oneshot
RemainAfterExit=yes
EnvironmentFile=-/etc/xmobile-dns-register.env
# при необходимости EnvironmentFile admin-related
ExecStart=/usr/local/sbin/fetch-firebase-key.sh <identity-domain>
# скрипт пишет в /dev/shm/… и exit 0 только при валидном JSON

[Install]
WantedBy=multi-user.target
```

Привязка Flexisip (unit или docker compose depends):

```ini
# фрагмент unit Flexisip / override
[Unit]
After=flexisip-fetch-firebase.service
Requires=flexisip-fetch-firebase.service
```

Для **docker**-Flexisip: oneshot на хосте до `docker start`/`compose up`, либо entrypoint контейнера, который ждёт файл (файл тогда в volume/tmpfs, смонтированный в контейнер).

Проверка после reboot:

```bash
test -s /dev/shm/firebase-service-account.json && echo ok || echo MISSING
# или
test -s /etc/flexisip/secrets/firebase-service-account.json && echo ok
```

Если файла нет — в логах Flexisip ошибки FirebaseV1/auth, push не уходит.

### 7.5. Конфиг Flexisip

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
# project number : абсолютный путь к JSON (host path или path внутри контейнера)
firebase-service-accounts=123456789012:/etc/flexisip/secrets/firebase-service-account.json
# tmpfs-вариант:
# firebase-service-accounts=123456789012:/dev/shm/firebase-service-account.json
```

- **Не** использовать `firebase-projects-api-keys` (legacy API отключён Google).  
- Путь в `firebase-service-accounts` должен быть тем, что **видит процесс** Flexisip (в Docker — путь внутри контейнера = mount).  
- Несколько project number можно перечислить через пробел/формат Flexisip, если несколько приложений; обычно один.

### 7.6. Зависимость: google-auth

Flexisip для FCM v1 обновляет OAuth-токен через Python:

```bash
# на хосте, где исполняется helper (часто тот же, что proxy)
sudo apt install -y python3-pip
sudo pip3 install --break-system-packages google-auth
# либо venv + PATH, если unit явно указывает интерпретатор
```

В docker-образе proxy пакет должен быть уже в образе или на host при volume-helper — как принято в вашем образе.

### 7.7. Монтирование в контейнер Flexisip

Если proxy в Docker:

1. JSON на хосте (диск или `/dev/shm`).  
2. Bind-mount **только файла** (не всего secrets world-readable):

```yaml
# идея compose
volumes:
  - /etc/flexisip/secrets/firebase-service-account.json:/etc/flexisip/secrets/firebase-service-account.json:ro
  # tmpfs:
  # - /dev/shm/firebase-service-account.json:/dev/shm/firebase-service-account.json:ro
```

3. В `flexisip.conf` **внутри** контейнера — тот же path, что справа в volume.  
4. User процесса в контейнере должен читать файл (uid/gid или file mode).

Порядок boot: fetch-on-host (если tmpfs) → файл на месте → `docker start` Flexisip.

### 7.8. Проверка на сервере

```bash
# файл на месте и не пустой
stat /etc/flexisip/secrets/firebase-service-account.json   # или /dev/shm/…

# конфиг указывает на него
grep -n firebase-service-accounts /path/to/flexisip.conf

# после REGISTER клиента с push-параметрами и swipe:
docker logs <flexisip> 2>&1 | grep -iE 'push|firebase|PNR|110 Push|FirebaseV1' | tail -n 40
```

| Симптом | Действие |
|---------|----------|
| FirebaseV1 / auth errors | JSON битый/пустой; project number не тот; `google-auth` нет; права на файл |
| Push sent, нет звонка | `fork-late=false` или короткий fork timeout; клиент не успел REGISTER |
| После reboot push исчез | tmpfs без oneshot; или volume не смонтирован; Requires на fetch unit нет |
| 404 на входящем после долгого idle | `max-expires` слишком маленький |

Ожидаемый lab-тайминг cold start: INVITE → FCM ≈ 0.1 с → wake+REGISTER ≈ 10 с → 180.

---

## 8. Conference (группы + A/V)

### 8.1. Образ и патчи

- Образ conference **с VP8** (`libvpx` в runtime) — иначе A/V рвётся.
- Патч **wake offline**: устройства `ScheduledForJoining` снова приглашаются при сообщениях в группу (FCM-wake).
- Патч **no-ICE на focus**: ICE на focus с NAT-клиентами не завершается; symmetric RTP + `nat-addresses` = публичный IP узла.

### 8.2. Конфиг

- Listen `127.0.0.1:6064`; outbound на локальный proxy.
- `conference-factory-uris` / `conference-focus-uris` — **все** домены узла.
- `supported-media-types=audio video text`
- `state-directory` на **volume** — стабильный uuid focus (иначе дубли в Redis и мёртвые старые чаты).

### 8.3. Proxy: GRUU + RegEvent

- GRUU на Registrar (§4.2).
- Отдельный `flexisip --server regevent` на TCP **6065** + `[module::RegEvent]` в proxy — иначе междоменный FlexisipChat: 489 Bad Event, комната зависает.
- `reg-domains` = только **локальные** домены.
- Маршруты conference на foreign: `sips:<domain>:5061` для TLS-аккаунтов.

### 8.4. Клиент

`conferenceFactoryUri` = `sip:conference-factory@<domain>` (Advanced или brand/catalog default).

### 8.5. OPS после (пере)создания контейнера

```bash
redis-cli HLEN 'fs:conference-focus@<domain>'   # должно быть 1
# если больше — DEL ключей focus по доменам узла, restart conference
```

Не переключать live A/V-комнаты на audio-only без очистки конференций в БД — focus падает.

---

## 9. LIME (E2E)

### 9.1. Сервер

- PHP **lime-server release/1.3** (не C++ SDK).
- HTTPS на **том же** identity-domain: `https://{domain}/lime-server/lime-server.php`.
- Отдельный `lime.*` DNS не нужен.
- Digest auth к `accounts` (realm = domain аккаунта).
- Несколько доменов на одной БД: `LIME_LOCAL_DOMAINS`.
- Междомен: резолв peer через каталог (`lime_server_url` + primary IP). Партнёр должен быть в каталоге (`ours/active` + URL); иначе 401.
- Lab-домен за NAT может публиковать LIME через **relay** path на VPS-узле; в каталоге всё равно URL relay.

### 9.2. nginx

Linphone дописывает `;maddr=<ip>` в **path** HTTP. Для location LIME:

- `include fastcgi.conf` + фиксированный `SCRIPT_FILENAME`;
- **не** `try_files` / сниппеты, которые ищут файл с `;` в имени → 404.

### 9.3. Клиент / каталог

- `lime_server_url` в resolve.
- Клиент: `limeAlgo=c25519`, LIME enabled.
- Conference из §8 обязателен для группового E2E.

### 9.4. Smoke

```bash
curl -sk --resolve <domain>:443:<node-ip> -X POST \
  -H 'From: sip:<user>@<domain>;gr=test' \
  "https://<domain>/lime-server/lime-server.php" -D - -o /dev/null
# ожидается 401 + WWW-Authenticate: Digest
```

---

## 10. File-transfer

### 10.1. Политика

| Уровень | Правило |
|---------|---------|
| URL | `https://<domain>/file-transfer/hft.php` |
| Dial | IP из каталога; Host/SNI = domain |
| Лимит | **50 МБ** на nginx, PHP и hft **одинаково** (nginx/post чуть выше) |
| TTL | 7 суток + hourly cleanup tmp |
| Auth | digest; **`AUTH_REALM` = domain аккаунта** |

На multi-domain узле — отдельный hft-конфиг (realm) на каждый домен. Неверный realm → вечный 401.

Логи per-domain, хранение ≤ 2 суток, уровень MESSAGE = только сбои.

### 10.2. Smoke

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

## 11. Каталог — финальные поля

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

## 12. Клиент (минимум для приёмки)

На аккаунте домена:

1. Domain = имя каталога (не IP).  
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

## 13. Чеклист после установки

```bash
# Каталог
curl -fsS "https://<catalog-host>/v1/resolve?domain=<domain>"

# MySQL + Admin
curl -fsS http://PLACEHOLDER_ADMIN_HOST/health

# Registrar
redis-cli ttl "fs:<user>@<domain>"          # порядок года
redis-cli HLEN "fs:conference-focus@<domain>"  # 1

# LIME / HFT
# (команды §9.4 и §10.2 → 401 без учётки)

# Flexisip logs
# SOCI success on REGISTER; Push PNR; нет fallback-route / domain whitelist
```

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

---

## 14. Безопасность (краткий минимум)

- Секреты БД, Firebase, DNS hash — mode 600, минимальные unix-права.  
- Flexisip DB user — read-only.  
- Firebase JSON не в git; на диске или tmpfs.  
- Prod TURN с auth; `no-auth` только изолированный lab.  
- Антиспам (проверка живой регистрации вызывающего) — отдельная фаза после базового стека (`FLEXISIP_KB.md` §9).  
- Логи LIME/HFT с SIP-identity: ротация maxage ≤ 2 суток.

---

## 15. Что не входит в этот документ

- Пошаговые имена скриптов/путей конкретного репозитория хоста (они меняются).  
- Сборка offline-образов conference/Flexisip с машин без доступа к GitLab.  
- Политика multi-node failover Redis (contacts локальны на инстансе; emergency REGISTER на backup — клиентская логика).  
- Полный клиентский onboarding UI.

Операционная семантика после установки — в `FLEXISIP_KB.md` и `ADMIN_*.md`.
