# File transfer (файлы в чатах) — URL только из каталога

**Дата:** 2026-09-03  
**Статус:** check E2E (Motorola `100@x.com` → upload → Huawei `101@x.com` → download).  
**Обновлено:** 2026-09-12 — инцидент «файлы не отправляются» разобран и починен
на Germany-узле (шаблон vhost, nginx-лимит, PHP-лимиты, `AUTH_REALM`, cron TTL) —
см. раздел «Инцидент 2026-09-12» в конце документа.
**Обновлено:** 2026-09-13 — тем же `hft.php` принимаются **логи отладки из приложения**
(«Поделиться логами»): пустой аутентифицированный POST → 204, см. раздел в конце документа.

Правило «никаких обращений к внешним доменам вне контура» распространяется и на
**файлы в чатах** (`file transfer`), а не только на LIME-шифрование.

---

## Как устроено (канон, как у LIME)

- Клиент **не** хранит/не использует захардкоженные URL файловых серверов.
- URL берётся из DNS-каталога: `GET /v1/resolve?domain=...` → поле
  **`file_transfer_server_url`**.
- Для «наших» (catalog `ours:true`) доменов каталог отдаёт
  `https://<identity-domain>/file-transfer/hft.php` (на home-узле домена).
- Для **реального** домена (не catalog `ours:true`) этот же путь
  `https://<domain>/file-transfer/hft.php` настраивается на сервере (nginx) —
  домен в UI/код не зашивается.
- Dial идёт через `CatalogDnsHosts` (как LIME): TCP на `primary_external_ip`,
  SNI/Host остаются `<domain>`.

### Где обслуживается (live, 2026-09-12)

| Домен | Узел | Каталог | hft-конфиг (realm = домен) |
|---|---|---|---|
| `solsip.com` | Germany `152.53.150.194` | `ours:true` | `/etc/xmobile-file-transfer/hft-server.conf` |
| `sip.PLACEHOLDER_PROD_SERVER` | Germany `152.53.150.194` | `ours:false` (легаси) | `hft-server-sipPLACEHOLDER_PROD_SERVER.conf` |
| `x.com` | xrp1 `195.46.191.38` | `ours:true` (lab) | `/etc/xmobile-file-transfer/hft-server.conf` |

`AUTH_REALM` в hft-конфиге обязан совпадать с доменом аккаунта: код использует
его и как digest realm, и как домен в SQL-запросе к `accounts`. Поэтому на узле
с аккаунтами двух доменов — по конфигу на домен (как для LIME). Операционные
детали и лимиты — `xmobile-flexisip` `docs/FILE_TRANSFER.md`.

На xrp1 (домен `x.com`) уже развёрнут self-hosted
`flexisip-http-file-transfer-server` (`/var/www/xmobile-file-transfer/`, nginx
`media-x.com.conf` → `/(file-transfer|hft)` c php-fpm). curl E2E:
`POST /file-transfer/hft.php` digest → 200 + XML c URL; `GET /file-transfer/tmp/...`
digest → 200.

**Нужен PHP-модуль `php8.4-xml`** на сервере (иначе 500 `DOMDocument not found`
при upload). Установлен на xrp1.

### Хранение файлов (policy, выбрано 2026-09-03)

- TTL хранения: **7 суток** (`fhft_validity_period = 7*24*60*60`).
- Автоочистка: cron раз в час удаляет файлы старше 10080 минут:
  `/var/opt/belledonne-communications/flexisip-http-file-transfer-tmp -mmin +10080 -delete`.
- Лимит одного файла: **50 МБ** (`fhft_maximum_file_size_in_MB = 50`). Лимит задан
  на **трёх** уровнях и они обязаны совпадать: nginx `client_max_body_size 55m` ≥
  PHP `post_max_size = 55M` ≥ `upload_max_filesize = 50M` ≥ hft 50 МБ. Если
  nginx/PHP лимит меньше — файл умирает в nginx/PHP (413) без нормальной ошибки;
  если больше — сервер отвечает `400` и пишет в `hft.log`
  `file too large (limit of 50M bytes)`. Проверено: 49 MiB → 200, 51 MiB → 400.
- Бесконечного накопления нет (cron). Удаление чата **не** удаляет файл сразу —
  файл хранится до TTL и стирается автоматически (стандарт RCS/Flexisip).
- Логи сервера файлов: **пер-доменные** файлы
  (`hft-solsip.com.log`, `hft-sip.PLACEHOLDER_PROD_SERVER.log`, `hft-x.com.log` в
  `…/log/flexisip-http-file-transfer-server/`), ротация `logrotate` — `daily`,
  **хранение не более 2 суток** (`maxage 2`). Пишутся только сбои
  (`LogLevel::MESSAGE`), успешные отправки не логируются. Отключение домена —
  `define("fhft_logLevel", LogLevel::DISABLED);` в его hft-конфиге (без перезапуска).
  То же правило у LIME: `lime-<domain>.log` + `lime-<domain>.access.log`
  (`lime-solsip.com`, `lime-sip.PLACEHOLDER_PROD_SERVER`, `lime-x.com`, `lime-relay-x.com`),
  отключение — `define("lime_logLevel", LogLevel::DISABLED);`.
  Детали и команды проверки — `xmobile-flexisip` `docs/LOGS.md`.

---

## Клиент (android)

Файлы:
- `FileTransferEndpointResolver.kt` — логичный/достижимый URL из `file_transfer_server_url` каталога;
  `isReachableUrl`, `isCatalogManagedUrl`, `isStaleNonCatalogUrl` (ломаные/relay/upstream).
- `FileTransferServerDefaults.kt` — `syncCoreRuntimeUrl()`: ставит `core.fileTransferServer`
  из каталога; `sanitizeUpstreamUrl()` чистит Belledonne upstream.
- `CoreContext` — при старте: `sanitizeUpstreamUrl()` + `ensureRuntimeForAccount()`.

Как это ломается и как чиним (см. `LIME_DIAL_FIX.md` аналогично):

1. Если в `.linphonerc` (или в новом API) осталась строка
   `file_transfer_server_url=https://sip.PLACEHOLDER_PROD_SERVER/file-relay/<domain>/hft.php` —
   это **устаревший relay**, каталог его не знает. Upload пойдёт на relay → 404.
   Решение: удалить строку и дать `Core.fileTransferServer` заполниться из каталога.
   Слой кода `isStaleNonCatalogUrl` распознаёт такие relay и позволяет заменить их каталогом.

2. Если `file_transfer_server_url` в `.linphonerc` указывает на `files.linphone.org` —
   это upstream; `FileTransferServerDefaults.sanitizeUpstreamUrl()` очищает его.

## Проверка

```bash
# на сервере (digest от любого аккаунта домена)
curl -k --digest -u 100:100 -H "From: <sip:100@domain>" \
  -F "File=@test.txt" "https://<domain>/file-transfer/hft.php"

# в клиенте после старта:
# [Domain Catalog] resolve … file_transfer=[https://<domain>/file-transfer/hft.php]
```

## Файлы / docs

- `xmobile-flexisip`: `deploy/…/install-file-transfer-on-*.sh`, nginx
  `media-*.conf` (см. `xmobile-flexisip` docs `FILE_TRANSFER.md`).
- Клиентский код каталога: `org.linphone.core.dns`.

---

## Инцидент 2026-09-12 — файлы перестали отправляться (немецкий узел)

**Симптом:** в чатах не отправляются файлы; в клиенте URL корректный
(`.linphonerc: file_transfer_server_url=https://solsip.com/file-transfer/hft.php`,
взятый из каталога), каталог тоже отдаёт этот же URL — ломался **сервер**.

**Что было сбито на Germany-узле (`152.53.150.194`, домен `solsip.com`)** —
четыре независимые поломки, каждая сама по себе убивает отправку:

| # | Что | Как проявлялось |
|---|-----|-----------------|
| 1 | живой vhost `lime-solsip.com.conf` был отрендерен из **старой** ревизии `deploy-PLACEHOLDER_PROD_SERVER/nginx/lime-catalog-domain.conf` — без `location /file-transfer/` | `POST https://solsip.com/file-transfer/hft.php` → **404** (nginx) |
| 2 | нигде не было `client_max_body_size` → дефолт nginx **1 МБ** | любое реальное вложение → **413** до PHP |
| 3 | `php.ini` (fpm 8.3): `upload_max_filesize=50M`, `post_max_size=55M`, при этом политика в доке была заявлена как 256 МБ → рассинхрон трёх уровней лимитов | файл >50 МБ → 413/500 вместо нормальной ошибки |
| 4 | `AUTH_REALM="xmobile.com"` в `/etc/xmobile-file-transfer/hft-server.conf`, а аккаунты живут в домене `solsip.com`. Код (`common.php: check_user_authentication/authenticate`) использует `AUTH_REALM` **и как realm, и как домен для SQL-запроса** к `accounts` | постоянный **401**; в `hft.log`: `WARNING : User 100 not found in db upon request_authentification` |
| 5 | не было cron автоочистки `flexisip-http-file-transfer-tmp` (policy 7 суток) | файлы копились бы бесконечно |

Отдельно: `solsip.com` в публичном DNS указывает на парковочные IP
(`3.33.152.147`, `15.197.142.173`) — клиент это не задевает (dial идёт через
`CatalogDnsHosts` на `primary_external_ip`), но `curl`/любой внешний клиент без
`--resolve` до узла не дойдёт. Это ожидаемо, не поломка.

**Фикс (выполнен 2026-09-12, инфра-as-code):**

- `deploy-PLACEHOLDER_PROD_SERVER/nginx/lime-catalog-domain.conf` — в блок file-transfer добавлен
  **`client_max_body_size 55m`** (обязателен, иначе дефолт nginx 1 МБ);
- живые vhost'ы `lime-solsip.com.conf` и `lime-sipPLACEHOLDER_PROD_SERVER.conf` перерендерены
  с блоками `/file-transfer/hft.php` и `/file-transfer/tmp/<name>` (скачивание
  через `download.php`); у `sip.PLACEHOLDER_PROD_SERVER` — свой hft-конфиг
  (`hft-server-sipPLACEHOLDER_PROD_SERVER.conf`, `AUTH_REALM=sip.PLACEHOLDER_PROD_SERVER`), как и для LIME;
- `deploy-PLACEHOLDER_PROD_SERVER/etc-secrets/PLACEHOLDER_PROD_SERVER/xmobile-file-transfer/hft-server.conf` —
  конфиг hft в репозитории: `AUTH_REALM="solsip.com"` (**домен идентичности vhost**,
  один realm на эндпоинт), `fhft_maximum_file_size_in_MB=50`, лог-файл;
- `deploy-PLACEHOLDER_PROD_SERVER/scripts/install-file-transfer-on-PLACEHOLDER_PROD_SERVER.sh` — идемпотентный
  установщик: конфиг + каталоги + `php.ini` лимиты 256M/260M + cron TTL + проверка
  vhost + E2E upload/download.

**Проверка (E2E, выполнена):**

```bash
# на узле: digest upload 20 байт и 5 МБ
curl -sk --http1.1 --digest -u 100:100 -H 'From: <sip:100@solsip.com>' \
  --resolve solsip.com:443:127.0.0.1 -F "File=@/tmp/t.txt" \
  https://solsip.com/file-transfer/hft.php          # → 200 + XML c data url
# скачивание по полученному url — 200, sha256 совпадает
```

Результат: upload/download round-trip 200 ↔ 200 (20 Б и 5 МБ, sha256 совпал),
TTL в ответе `until` = +7 суток, файлы появились в
`/var/opt/belledonne-communications/flexisip-http-file-transfer-tmp`.

**На что смотреть при следующей поломке (порядок диагностики):**

1. `nginx -T | grep -c file-transfer/hft.php` — есть ли блок в живом конфиге;
2. `client_max_body_size` в vhost (по умолчанию 1 МБ!);
3. `curl` smoke: без авторизации должен быть **401** (а не 404/413);
4. `tail /var/opt/belledonne-communications/log/flexisip-http-file-transfer-server/hft.log` —
   `User … not found in db` = расхождение `AUTH_REALM` и домена аккаунта;
5. на клиенте: `[Domain Catalog] resolve … file_transfer=[…]` и URL в `.linphonerc`.

---

## Ревизия 2026-09-12 — x.com (xrp1) и sip.PLACEHOLDER_PROD_SERVER (Germany)

Проверены и приведены к одному канону все три файловых эндпоинта (детали —
`xmobile-flexisip` `docs/FILE_TRANSFER.md`):

| Что | `solsip.com` (Germany) | `sip.PLACEHOLDER_PROD_SERVER` (Germany) | `x.com` (xrp1) |
|---|---|---|---|
| `location /file-transfer/` в vhost | ✔ | ✔ (добавлен: был только LIME) | ✔ (был) |
| `client_max_body_size` | 55m | 55m | 55m (было 50m — резал ровно 50 МБ с overhead) |
| hft-конфиг / `AUTH_REALM` | `hft-server.conf` / `solsip.com` | `hft-server-sipPLACEHOLDER_PROD_SERVER.conf` / `sip.PLACEHOLDER_PROD_SERVER` (новый, как realm LIME) | `hft-server.conf` / `x.com` |
| `fhft_maximum_file_size_in_MB` | 50 | 50 | 50 |
| PHP (fpm) | 8.3, 50M/55M | 8.3, 50M/55M | 8.4, 50M/55M |
| cron TTL 7 суток, каталог логов | ✔ (добавлены) | ✔ (общий) | ✔ (был) |
| E2E (без авторизации → upload → download) | 401 → 200 → 200 | 401 → 200 → 200 | 401 → 200 → 200 |
| Граница 50 МБ | 49 MiB → 200, 51 MiB → **400** + `file too large (limit of 50M bytes)` | — | 49 MiB → 200, 51 MiB → **400** |

Плюс убраны грабли конфигурации (Germany):
- дублирующий `listen 80 / server_name sip.PLACEHOLDER_PROD_SERVER` во vhost LIME удалён —
  HTTP-фас домена единственный (`sip.PLACEHOLDER_PROD_SERVER.conf`: ACME + `/health` +
  30x для `/lime-server/` и `/file-transfer/`); было `conflicting server name … ignored`
  и 404 на port-80 из-за случайного победителя;
- бэкапы vhost'ов больше не кладутся в `sites-enabled` (nginx их тоже читает →
  второй владелец имени) — только `/root/nginx-backups/`.

---

## Логи отладки из приложения («Поделиться логами») — тот же hft.php

**Дата:** 2026-09-13 · **Статус:** работает (лог с lab-телефона приземлился на Germany-узел).

- Клиент: `LogCollectionDefaults.kt` при старте ядра ставит `core.logCollectionUploadServerUrl`
  = `file_transfer_server_url` домена из каталога (`https://<domain>/file-transfer/hft.php`)
  и **вычищает** upstream-адреса linphone.org (`sanitizeUpstreamUrl`) — журналы не уходят
  на чужой сервер (см. NO_HACKS).
- Сервер: принимает `hft.php` (digest по SIP-аккаунту из `xmobile_sip.accounts`), файлы
  складывает в `/var/opt/belledonne-communications/flexisip-http-file-transfer-tmp/`.
  Политика, ротация и чтение — `xmobile-flexisip` `docs/LOGS.md`.

**Инцидент 2026-09-13 — логи не доходили.** SDK сначала делает **пустой аутентифицированный
POST** (RCS 3.5.4.8), а `hft.php` отвечал на него `400` → SDK прекращал выгрузку, файла на
сервере не появлялось (и в `hft.log` тишина: успешные отправки не логируются by design).
Починено на **обоих узлах** (Germany `solsip.com` и lab xrp1 `x.com`): пустой POST после
успешной digest-аутентификации → **204**. Проверка: `204`, затем `200` (+ XML с `data url`);
на Germany так приехал `linphone_log.gz` (~117 КБ).

**Диагностика при следующей поломке:**

```bash
# сервер: пусто в tmp-каталоге?
sudo ls -lt /var/opt/belledonne-communications/flexisip-http-file-transfer-tmp/ | head -n 5
sudo tail -n 20 /var/opt/belledonne-communications/log/flexisip-http-file-transfer-server/hft-solsip.com.log
# клиент: какой URL ядро реально использует
#   [Log Collection Defaults] Setting logs upload URL to [https://solsip.com/file-transfer/hft.php]
```

Ресивер `hft.php` **не** хранится в git: рабочая копия — `/var/www/xmobile-file-transfer/`,
upstream-референс — на узле в `deploy-PLACEHOLDER_PROD_SERVER/vendor/flexisip-http-file-transfer-server/`;
после обновления из upstream патч `204` накладывать заново.