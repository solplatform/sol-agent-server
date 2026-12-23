# Flexisip / XMobile — база знаний

> Канон по серверной части XMobile: proxy, registrar, push, медиа, чат, LIME, файлы, антиспам.
> Репозитории: `xmobile-flexisip` (сервер), `xmobile` (Android), `xmobile-dns` (каталог), `xmobile-admin` (админы/абоненты).
>
> **Инфраструктурное решение:** серверные компоненты в продукте — на обычном хостинге/VPS с публичным маршрутизируемым IP. Узел за домашним роутером (NAT/DMZ) — только lab/dev, не целевой деплой.

---

## 1. Топология и роли узлов

| Роль | Где крутится | Типичные домены | Scope |
|------|--------------|-----------------|--------|
| **VPS-узел (хостинг)** | Публичный VPS, без NAT на стороне сервера | домены каталога (`ours:true`), легаси-домены обменника | Proxy, Redis, Conference, LIME, File-transfer, Coturn, Admin API |
| **Lab-узел (за NAT)** | Домашний сервер, WAN через роутер (DMZ/проброс) | lab-домен каталога | То же для разработки; hairpin/STUN/Contact — особые кейсы |

Один lab-узел; резервный home-узел **не используется**.

### Порты (оба типа узлов)

| Протокол | Порт | Назначение |
|----------|------|------------|
| TCP | 5060 | SIP |
| TLS | 5061 | SIPS |
| UDP | 3478 | STUN/TURN (Coturn) |
| UDP | 49152–49252 | Coturn relay |
| UDP | 10000–20000 | MediaRelay (Flexisip) |
| localhost TCP | 6064 | flexisip-conference |
| localhost TCP | 6065 | RegEvent (`module::RegEvent`) |
| TCP | 8092 | xmobile-admin API |

На lab-узле за роутером те же порты должны быть проброшены (DMZ или explicit forward). На VPS — firewall хостинга.

---

## 2. Принципы продукта (NO_HACKS)

1. **Identity ≠ route.** Domain в UI = имя из каталога. IP приходит из `GET /v1/resolve`, в поле Domain не подставляется.
2. **Нет белых списков доменов** для INVITE/MESSAGE. Чужой домен проходит ту же проверку, что свой (живая регистрация вызывающего — §9).
3. **Клиент маршрутизирует** cross-domain INVITE по каталогу (IP обменника callee). Proxy **не** использует `fallback-route`.
4. **Каталог — источник правды** для IP, `lime_server_url`, `turn_enabled`, STUN host.
5. **Auth = MySQL (SOCI)** + Admin API. File-only `users.db.txt` — только lab/legacy, не коммерческий путь.

---

## 3. Authentication и абоненты

### 3.1. Flexisip Auth

```ini
[module::Authentication]
db-implementation=soci
soci-backend=mysql
# realm пустой → challenge realm = From-domain
filter=request.method == 'REGISTER'   # lab: INVITE/MESSAGE без digest
```

- HA1 = `MD5(user:domain:password)`, отдельно на каждый identity-domain.
- Lab: локальная MariaDB на loopback (отдельный порт от системной).
- VPS: host MySQL, та же схема `xmobile_sip`.

**Продуктовый стек:** MySQL `accounts` + **xmobile-admin** (`:8092`) + Flexisip SOCI — ставятся вместе с Flexisip. Без этого нет коммерческого управления абонентами.

### 3.2. Registrar

- Backend: **Redis** (локальный на каждом узле), **только 127.0.0.1**. MySQL для contacts **не** поддерживается.
- **Персистентность обязательна:** named volume + AOF. В Redis — bindings `fs:<user>@<domain>` и `fs:conference-focus@<domain>`; без volume рестарт/пересоздание контейнера теряет всё (входящие и группы → 404), а при `max-expires=год` клиенты не перерегистрируются до открытия приложения. Пароль Redis Flexisip 2.6 не поддерживает → порт наружу не публиковать (`-p 127.0.0.1:6379:6379`).
- `max-expires=31536000` (1 год) — иначе binding протухает за час → 404 на входящих.
- `max-contacts-by-aor=1`
- `enable-gruu=true` + `unique-id-parameters=+sip.instance` — **обязательно** для FlexisipChat.
- В `[global]`: стабильный `unique-id` (16 hex), иначе pub-GRUU пустой → conference отвечает 603 Decline.

### 3.3. Failover REGISTER

При недоступности primary клиент может сделать emergency REGISTER на backup. Contacts живут в **локальном** Redis узла: общий Redis не оживляет TCP/`fs-conn-id` другого инстанса. В текущем lab backup home-узел снят — один lab-узел.

---

## 4. Каталог DNS и TLS CA

### 4.1. Resolve

```bash
curl -fsS 'https://<catalog-host>/v1/resolve?domain=<domain>'
```

Ключевые поля: `primary_external_ip`, `lime_server_url`, `turn_enabled`, `ours`, `active`.

Узел за динамическим WAN **обязан** обновлять каталог при смене IP (boot → всегда POST; watch/hourly → POST если resolve расходится). На VPS с постоянным IP — по политике оператора.

### 4.2. Catalog TLS CA (псевдо-домены)

Собственный корневой CA для SIP TLS на доменах каталога.

- Сертификат = DNS-имя (`SAN=DNS:<domain>`). **Без IP.**
- IP из каталога может меняться; в сертификат не пишется.
- Клиент проверяет имя домена, TCP-dial идёт на IP из resolve (route).
- Trust: корневой сертификат → APK (`Core.rootCa`).

Операции: выпуск корневого CA, выпуск leaf на домен(ы) с SAN, доставка root trust в клиентский APK. IP в сертификат не включать.

**Лимит доменов на один Flexisip-инстанс:** порядка 30–50 имён в одном leaf SAN (практика выпуска/ротации). Больше — отдельный узел или группа доменов. `catalog.hosts` на узел ≤ ~1000 записей.

Настоящие (не каталожные) домены в `domain_records` как псевдо-домены с нашим CA **не** добавляются.

---

## 5. Inter-domain (федерация)

### 5.1. Модель

Каждый обменник обслуживает свой набор локальных доменов. Для lab-связки:

- Lab-узел: lab-домен каталога.
- VPS-узел: рабочие домены каталога + легаси-домен обменника.

Механизм Flexisip:

1. `accept-domain-registrations=true`
2. `domain-registrations.conf` — исходящий REGISTER соседнему узлу (URI **в angle brackets** `<sip:…>`).

**Политика на Flexisip 2.6 + TLS-клиенты:** domain-registrations между узлами в lab **выключены** (риск fork/restart). Cross-domain INVITE маршрутизирует **клиент** по каталогу → IP обменника callee. `fallback-route` **не** ставить.

```ini
[module::Router]
fork-late=true
parent-domain-fallback=false
# do not set fallback-route
call-fork-current-branches-timeout=45
```

### 5.2. Запрещено: domain whitelists в Forward/Router

Фильтры вида `request.uri.domain in '…'` для INVITE **ломают** локальный fork: после rewrite R-URI становится `sip:user@<client-ip>;fs-conn-id=…`, хост уже не имя домена регистратора.

**Допустимый Forward filter (lab):**

```ini
[module::Forward]
filter=!(request.method == 'SUBSCRIBE' && request.uri.domain contains 'linphone.org')
```

`routes-config-path` — только для conference identities (`conference-focus` / `conference-factory`) на чужой домен. Адреса подставляет `xmobile-dns-sync-hosts` в `/etc/hosts` контейнеров (системный `/etc/hosts` хоста не заменяется).

### 5.3. Клиент (cross-domain)

| Что | Куда |
|-----|------|
| REGISTER / same-domain | home registrar IP из каталога |
| Cross-domain INVITE | **callee** exchange IP из каталога |
| STUN/TURN | **home** exchange (у caller и callee — каждый свой) |

Клиент: перед `inviteAddressWithParams` выставляется route на обменник callee (`DomainCatalogController.applyRegistrarRouteIfNeeded()`).

### 5.4. Перевод звонка (REFER)

Отдельной серверной настройки нет. Модель «трансферат звонит цели»:

1. Переводящий шлёт `REFER` текущему собеседнику с `Refer-To: <цель>`.
2. Трансферат отвечает 202, удерживает исходный вызов, **сам** набирает цель (обычный исходящий INVITE → регистрация, федерация, push, антиспам).
3. Прогресс — через NOTIFY.

Диагностика по логам proxy:

- нет REFER → клиент не отправил;
- REFER без 202 → не дошёл до трансферата (регистрация/Path/TLS);
- 202 + нет INVITE к цели → трансферат не обработал REFER;
- INVITE + 4xx/6xx → отказ на стороне цели (антиспам/занято/отклонение);
- INVITE + 408/480 → цель не ответила (push/сеть/устройство).

`INVITE sip:conference-factory@…` — это конференция, не перевод.

---

## 6. STUN / ICE / TURN / MediaRelay

### 6.1. Продуктовая схема

| Параметр | Значение |
|----------|----------|
| STUN host | домен каталога (`entry.domain`), резолв через `catalog.hosts` → `primary_external_ip` |
| Port | UDP 3478 |
| ICE | вкл. |
| TURN | вкл. (`turn_enabled=true` в каталоге на **всех** рабочих доменах) |
| TURN creds в APK | нет — Coturn `no-auth` в lab |
| Relay ports | UDP 49152–49252 (~50–80 одновременных релэй-звонков на ноду) |
| MediaRelay | **вкл.** |

```ini
[module::MediaRelay]
enabled=true
force-public-ip-for-sdp-masquerading=true
sdp-port-range-min=10000
sdp-port-range-max=20000
force-relay-for-non-ice-targets=true
```

MediaRelay маскирует приватные IP в SDP (локальные интерфейсы, VPN, USB-tether) на публичный IP узла.

### 6.2. Coturn

- На каждом обменнике свой Coturn.
- За NAT (lab): `external-ip` в формате `public/private` (WAN/LAN), иначе XOR-RELAYED-ADDRESS может быть неверным.
- На VPS: `external-ip` = публичный адрес узла.

**Ёмкость:** при пуле ~100 UDP-портов — порядка 50 релэй-слотов на ноду (на звонок 1–2 allocation; оба конца на одном Coturn → ближе к нижней границе). Расширение: увеличить диапазон портов в `turnserver.conf` **и** тот же диапазон на firewall.

**Риск lab:** `no-auth` открыт сети. В продукте — TURN REST `use-auth-secret`, креды выдаёт сервер/каталог, не APK. До этого — `user-quota` / `total-quota` и мониторинг портов.

Междоменный звонок грузит Coturn **обоих** home (caller и callee).

### 6.3. Клиент

- STUN + ICE + TURN без username/password в APK.
- `net.dont_default_to_stun_candidates=1` — default candidate = host, relay = fallback (иначе медиа стартует через Coturn даже при доступном P2P).
- Для `ours:false` авто-STUN/TURN **не** заполняется (на чужом домене Coturn может отсутствовать).
- После обновления клиента: force-stop → открыть, чтобы `syncNatPolicyForAllAccounts` применил политику.

### 6.4. Типичный сбой «дозвон есть, звука нет»

Симптом: SIP/SRTP согласованы, RTP не идёт. Часто у одной стороны нет relay-кандидата при `turn_enabled=false` в каталоге, а host/srflx не сходятся (разные NAT, одинаковые приватные подсети). Проверять `turn_enabled` у **обоих** доменов и живость Coturn снаружи (Allocate Success).

### 6.5. Lab за роутером (hairpin)

Обращение телефона в той же LAN к WAN-адресу узла идёт через hairpin: peer/srflx/Contact часто показывают адрес роутера, а не телефона. Это **не** причина «нет 180» (там обычно Path/TLS SAN). Сигнализация опирается на `contact-correction` + доставку по живому TLS (`fs-conn-id`). Медиа — через Coturn home-узла; не подставлять адрес роутера в `external-ip` Coturn как private.

Публичный чужой STUN (сторонние сервисы) политикой проекта **запрещён**.

---

## 7. Push (FCM)

Включён на primary-узлах. На emergency backup клиент **не** шлёт `pn-prid`.

```ini
[module::Registrar]
max-expires=31536000

[module::Router]
fork-late=true                    # обязательно: иначе 503 до wake-REGISTER
call-fork-timeout=45
call-fork-current-branches-timeout=45

[module::PushNotification]
enabled=true
firebase=true
firebase-service-accounts=<project-number>:/etc/flexisip/secrets/firebase-service-account.json
```

**Не использовать** legacy `firebase-projects-api-keys`.

На хосте Flexisip: Python `google-auth` (OAuth refresh для FCM v1). JSON service account → `/etc/flexisip/secrets/` (права только сервису).

### Тайминги (lab, cold start после swipe)

INVITE → FCM ≈ 0.1 с → wake + REGISTER ≈ 10 с → 180 Ringing ≈ 11 с. `call-fork-timeout=45` оставлять: существенно большие значения в lab ломали регистрацию дополнительных SIP-аккаунтов.

### Проверка

```bash
# binding с push
redis-cli HGETALL 'fs:<user>@<domain>'   # pn-prid / pn-provider, TTL

# логи
docker logs <flexisip> 2>&1 | grep -E 'makePushNotification|PNR|110 Push|fork-late' | tail -n 40
```

| Симптом | Действие |
|---------|----------|
| Push sent, нет звонка | `fork-late=false` → включить; иначе клиент не успел REGISTER |
| REGISTER без pn-prid | клиент: FCM token, domain в `push.compatibleDomains`, не backup-режим |
| 404 при живом аккаунте | в живом `flexisip.conf` `max-expires` уехал на час → вернуть год, restart, проверить TTL в Redis |
| После рестарта Redis нет `fs:<user>@<domain>` | Redis без volume/AOF → bindings потеряны; volume + AOF, клиент перерегистрируется при открытии приложения |
| FirebaseV1 / auth errors | `google-auth`, права на JSON, верный project number |

Push будит и **INVITE**, и **SIP MESSAGE** (Basic IM). Группы/LIME используют тот же механизм + conference wake-патч.

---

## 8. Групповой чат (FlexisipChat) + LIME E2E

**Целевой хост групп и E2E — VPS-узел.** Lab-узел — Basic IM и отладка; группы/E2E поднимают на публичном хостинге.

### 8.1. Зависимости

| Функция | Сервер | Клиент |
|---------|--------|--------|
| Basic 1:1 текст | proxy | — |
| Групповой чат | flexisip-conference `:6064` | `conferenceFactoryUri=sip:conference-factory@<domain>` |
| E2E IM | lime-server HTTPS + conference | `limeServerUrl` + `limeAlgo=c25519` |

### 8.2. Conference

- Образ с VP8 (`libvpx`) и offline-сборкой (gitlab-сабмодули с VPS часто недоступны).
- **Обязательные патчи:**
  - wake offline: джойн устройств в `ScheduledForJoining` при сообщениях в группу (иначе FCM не будит, сообщения не раздаются).
  - no-ICE на focus: ICE на focus за NAT-клиентами не завершается; медиа — symmetric RTP + `nat-addresses`.
- `supported-media-types=audio video text`
- `state-directory` на volume — стабильный uuid focus. Без этого при каждом пересоздании контейнера новый instance-id → дубли в Redis и «мёртвые» старые чаты.

**Дубли focus в Redis** (после пересоздания контейнера):

```bash
redis-cli HLEN 'fs:conference-focus@<domain>'   # должно быть 1
# если больше — DEL ключей focus по доменам узла и restart conference
```

**Focus регистрируется один раз при старте conference-контейнера** (expire ~68 лет, сам не перерегистрируется). Если Redis потерял данные (нет volume/AOF, рестарт, `FLUSHALL`) — `MESSAGE`/`SUBSCRIBE` на `conference-focus@<domain>` → `404 Not Found` (`No contact found`), в клиенте `Unable to send chat message … subscription … errored out` / `NotDelivered` (1:1 при живом binding работает). Лечение: `docker restart xmobile-flexisip-conference`, проверить `HLEN` = 1; профилактика — персистентный Redis (volume + AOF).

`conference-factory-uris` / `conference-focus-uris` должны перечислять **все** домены, которые обслуживает узел.

### 8.3. LIME

- Vendor: PHP `lime-server` **release/1.3** (не C++ SDK из linphone-sdk).
- Endpoint: `https://{domain}/lime-server/lime-server.php` (поле каталога `lime_server_url`).
- HTTPS на домене каталога; отдельный `lime.*` DNS не нужен.
- Междоменный LIME: сервер резолвит чужой домен через каталог на каждый запрос. Статического списка foreign domains нет.
- Условие федерации: партнёр в каталоге (`ours:true`, `active:true`, задан `lime_server_url` + primary IP). Иначе HTTP 401 на стороне вызывающего.
- Несколько доменов на одной БД `lime`: перечислить в `LIME_LOCAL_DOMAINS` — обмен ключами локальный, без федерации.
- Lab-домен за NAT может публиковать LIME через **relay** на VPS-узле (`/lime-relay/<domain>/…`), в каталоге всё равно `ours:true` и URL relay.

**Quirk SDK:** Linphone дописывает `;maddr=<ip>` в **path** HTTP-запроса. Nginx: `include fastcgi.conf` + фиксированный `SCRIPT_FILENAME`; **не** `try_files` / сниппеты, которые ищут файл с `;` в имени → 404.

### 8.4. RegEvent для междоменного FlexisipChat

На каждом узле: процесс `flexisip --server regevent` на TCP 6065 + `[module::RegEvent]` в proxy. Conference подписывается на RFC 3680 `Event: reg` удалённого участника. Без RegEvent proxy форкает служебный SUBSCRIBE на телефон → 489 Bad Event → создание комнаты зависает.

В маршрутах conference — **только домены** и актуальный transport. Для TLS-аккаунтов: `sips:<domain>:5061`, не `sip:<domain>:5060;transport=tcp`. `reg-domains` = только **локальные** SIP-домены (иначе Router считает foreign локальным → 404 до Forward).

Клиент публикует chat interests в каталог; `xmobile-dns-sync-hosts` подтягивает peer-домены в `catalog.hosts` контейнеров (лимит ~1000, TTL, без замены системного `/etc/hosts`).

### 8.5. A/V конференции

На VPS-стенде A/V проверен (два клиента, звук и видео). Три класса поломок, которые уже учтены в образе/конфиге:

1. Нет видеокодеков в образе focus → собирать с системным `libvpx`.
2. Полный ICE на focus не завершается → патч отключения ICE на focus, `nat-addresses`, symmetric RTP.
3. Несколько одинаковых контактов focus в Redis → одна привязка + `state-directory`.

Грабля: перевод `supported-media-types` с video на audio-only при живых A/V-комнатах в БД → крах focus при рестарте. Сначала завершить/удалить такие конференции.

---

## 9. Антиспам

### 9.1. Сервер

Модуль проверки регистрации вызывающего (рабочее имя `module::TrustedInbound`): на каждый входящий INVITE/MESSAGE к абонентам узла.

1. Нормализация `From` → поиск живого binding в локальном Redis.
2. Домен наш, binding нет → `unverified`.
3. Домен чужой → узел-владелец через каталог (псевдо-домен) или RFC 3263 DNS (реальный SIP-домен) → проверка регистрации (`SUBSCRIBE Event: reg` / запасной OPTIONS).
4. Нет данных / таймаут / узел недоступен → `unverified` (**fail-closed**).

**Нет** понятия «доверенный домен» и статических allow/deny-списков доменов. `trusted-hosts` транспортного слоя (служебный трафик узлов) на проверку `From` не влияет.

Режимы:

- `strict` (default): `unverified` → 403/486 (звонок), тихий дроп или 403 (MESSAGE).
- `tag`: запрос пропускается + заголовок `P-XMobile-Verified: verified|unverified|unverifiable` для клиентских правил.

Дополнительно (hardening/фазы): anti-spoof (сверка flow/адреса с binding, осторожно с NAT/hairpin), rate-limit свежих аккаунтов, `DoSProtection`.

### 9.2. Клиент

Единый классификатор: чёрный список → записная книжка → серверный тег → правила по умолчанию → вердикт `BLOCKED | TRUSTED | UNKNOWN_VERIFIED | UNKNOWN`.

Звонки:

- **A** «умный экран» (default): не-контакт звонит как обычно; действие «В чёрный список» на экране входящего.
- **B** «жёсткий автоотказ» (per-account, default выкл): авто-отклонение не-контактов + тихое уведомление с «В контакты / В ЧС».
- **Silent** вместе с B: полный дроп без уведомлений (сценарий атаки).

Сообщения: тихие от незнакомых (verified); раздел «Не из контактов»; автоудаление непрочитанных комнат `unknownSender` (default 30 дней, настройка 7/30/90/выкл).

ЧС: шифрованное хранилище, тот же нормализатор, что у книги; звонок из ЧС — авто-отклонение «Заблокировано»; сообщение — без уведомления, пометить прочитанным и удалить.

Все параметры антиспама по умолчанию **вкл**, кроме B и silent. Каждое отключаемо. Per-account.

Фазы внедрения: 1 сервер → 2 клиент-ядро (classifier, store, blacklist, настройки) → 3 UX книги → 4 UX сообщений → 5 per-user override на сервере, sync ЧС, rate-limit, anti-spoof.

---

## 10. File transfer

| Что | Правило |
|-----|---------|
| URL | логический `https://<identity-domain>/file-transfer/hft.php` |
| Dial | TCP на `primary_external_ip` каталога; SNI/Host = домен |
| Лимит | **50 МБ** на всех уровнях |
| TTL | 7 суток + hourly cleanup tmp |
| Auth | digest; `AUTH_REALM` = **домен аккаунта** |

Три уровня лимита **обязаны совпадать**:

| Уровень | Ориентир |
|---------|----------|
| nginx | `client_max_body_size` чуть выше лимита (чтобы отдать управление приложению) |
| PHP | `upload_max_filesize` = лимит, `post_max_size` чуть выше |
| hft | `fhft_maximum_file_size_in_MB` = лимит |

Если nginx/PHP меньше hft — клиент видит 413/пустой ответ до нормальной RCS-ошибки. Если больше — hft отдаёт 400 и пишет в лог «file too large».

На узле с несколькими доменами аккаунтов — **отдельный** hft-конфиг (и realm) на каждый домен. Если `AUTH_REALM` не задан, realm берётся из `From` сырым (с `<>`) → домен в SQL битый → 401.

Логи per-domain, ротация daily / maxage 2 суток, уровень `MESSAGE` (только сбои; успешные upload/download не пишутся).

Правило деплоя: правка vhost/шаблона = пере-рендер из репозитория + E2E-проверка, не «починить только на сервере». Бэкапы vhost не оставлять в `sites-enabled` (nginx подхватит → conflicting server name).

---

## 11. Логи (общая политика)

| Сервис | Где | Ротация |
|--------|-----|---------|
| Flexisip | docker logs / journal | по политике хоста |
| LIME | `…/log/lime-server/lime-<domain>.log` (+ access) | daily, rotate 2, **maxage 2** |
| File-transfer | `…/log/…/hft-<domain>.log` | daily, rotate 2, **maxage 2** |
| nginx | штатный logrotate | — |

Отключение LIME/HFT: `LogLevel::DISABLED` в conf домена (перезапуск не нужен). Уровень `MESSAGE` у LIME пишет SIP-идентичность — поэтому хранение не дольше 2 суток.

---

## 12. Checklist и типичные грабли

### Быстрый health

```bash
# Каталог
curl -fsS "https://<catalog-host>/v1/resolve?domain=<domain>"

# Registrar binding
redis-cli ttl "fs:<user>@<domain>"                    # ожидается порядок года
redis-cli HLEN "fs:conference-focus@<domain>"         # == 1
redis-cli info persistence | grep aof_enabled         # 1 — персистентность есть
docker inspect -f '{{.HostConfig.Binds}}' xmobile-redis  # xmobile-redis-data:/data
ss -tlnp | grep 6379                                  # только 127.0.0.1

# Push / fork-late
docker logs <flexisip> 2>&1 | grep -iE 'push|firebase|fork-late' | tail

# LIME жив (ожидается 401 + Digest)
curl -sk --resolve <domain>:443:<node-ip> -X POST \
  -H "From: sip:<user>@<domain>;gr=test" \
  "https://<domain>/lime-server/lime-server.php" -D - -o /dev/null

# File-transfer жив (ожидается 401, не 404/413)
curl -sk --http1.1 --resolve <domain>:443:<node-ip> -o /dev/null -w '%{http_code}\n' \
  "https://<domain>/file-transfer/hft.php"
```

### Грабли

| # | Проблема | Решение |
|---|----------|---------|
| 1 | Domain whitelist в Forward для INVITE | Запрещено; только block SUBSCRIBE→linphone.org |
| 2 | `fallback-route` | Не ставить на 2.6 (crash / mid-call death) |
| 3 | `fork-late=false` | Push-wake не успевает → 503; держать `true` |
| 4 | `max-expires` ~ час | Binding умирает → 404; год (`31536000`) |
| 5 | `turn_enabled=false` у домена | Нет relay → нет звука при жёстком NAT |
| 6 | MediaRelay выкл + private ICE host | RTP на немаршрутизируемый адрес → sent>0 received=0 |
| 7 | Дубли `fs:conference-focus@…` | DEL + restart; `state-directory` на volume |
| 8 | Нет GRUU / пустой `unique-id` | Conference 603 Decline |
| 9 | Нет RegEvent на :6065 | Междоменный FlexisipChat зависает (489) |
| 10 | `AUTH_REALM` ≠ domain аккаунта | HFT/LIME вечный 401 |
| 11 | nginx/PHP limit < hft | 413 до нормальной ошибки приложения |
| 12 | Path/RR host ≠ DNS SAN сертификата | Нет 180 → caller 408; advertize DNS-имя, pin hosts |
| 13 | LAN IP в `auth-domains` | Двойной 401 на public path; LAN только в aliases/transport |
| 14 | Coturn `external-ip` без private за NAT | Неверный XOR-RELAYED-ADDRESS |
| 15 | Узкий sdp-port-range с чётным max | RTCP = RTP+1; max делать нечётным |
| 16 | Мусорный PSTN/scanner INVITE на lab | Резать на firewall/PBX, не whitelist доменов на Flexisip |
| 17 | Образ conference без libvpx | Нет VP8 → A/V рвётся |
| 18 | ICE на conference focus | Не завершается с NAT-клиентами → патч no-ICE |
| 19 | Redis без volume/AOF | Рестарт/пересоздание → пропали bindings и `fs:conference-focus` → 404 на входящие/группу; volume + AOF |
| 20 | Redis `-p 6379:6379` наружу | Redis без пароля → RCE/майнер; только `-p 127.0.0.1:6379:6379` |

### Версии (ориентир lab)

- Flexisip: **2.6.x** (pin; 2.7 alpha в lab давал process restart на inter-domain fork).
- Conference: образ с VP8 + патчи wake/no-ICE.
- LIME server: **release/1.3**.

---

## 13. Внешние ссылки

| Тема | Где |
|------|-----|
| Flexisip Configuration | [wiki](https://wiki.linphone.org/xwiki/wiki/public/view/Flexisip/) |
| Conference server | [wiki](https://wiki.linphone.org/xwiki/wiki/public/view/Flexisip/Conference%20server/) |
| Push notifications (Flexisip) | [wiki](https://wiki.linphone.org/xwiki/wiki/public/view/Flexisip/Core%20servers/Configuration/Push%20notifications/) |
| Authentication (SOCI) | [wiki](https://wiki.linphone.org/xwiki/wiki/public/view/Flexisip/Core%20servers/Configuration/Authentication/) |

---

## 14. Backlog (серверная часть)

1. Антиспам фаза 1 — модуль проверки регистрации вызывающего (strict+tag), DoSProtection, регресс федерации и спуф.
2. Антиспам фазы 2–4 — клиент (classifier, ЧС, UX).
3. TURN auth (убрать открытый `no-auth` с публичных Coturn).
4. Per-user antispam override (Admin API), sync ЧС между устройствами.
5. Расширение пула портов Coturn при росте concurrent relay.
6. Brand/catalog defaults: `conferenceFactoryUri` и `lime_server_url` без ручного Advanced.
