# Flexisip Quick Start — installation plan step by step

Краткие команды для подъёма минимального обменника: Flexisip (SIP/IM), Redis registrar, Coturn, MediaRelay, Push (FCM), xmobile-admin. Плейсхолдеры: `<password>`, `<public-ip>`, `<domain>`, `<project-number>`.

### Шаг 1: Подготовка сервера

**Docker** — пакет `docker-compose-plugin` отсутствует в стандартных репозиториях Ubuntu. Сначала добавьте официальный Docker-репозиторий:

```bash
sudo apt update
sudo apt install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt update
```

> **Примечание:** Если `apt install docker-compose-plugin` выдаёт `Unable to locate package`, значит Docker-репозиторий не подключён — выполните шаги выше. В крайнем случае можно установить Compose плагин вручную, но это не рекомендуется, так как он не будет обновляться автоматически.

Теперь устанавливайте всё остальное:

```bash
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin mysql-server nginx php-fpm \
  python3-pip git curl redis-tools
sudo systemctl enable --now docker
```

Go нужен для сборки Admin (версия ≥ указанной в `go.mod` репозитория).

Проверка:

```bash
sudo docker run hello-world
docker compose version
docker --version
mysql --version
nginx -v
```

### Шаг 2: MySQL — БД и пользователи

```bash
sudo mysql -e "CREATE DATABASE IF NOT EXISTS xmobile_sip CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
```

```bash
sudo mysql <<'SQL'
CREATE USER IF NOT EXISTS 'xmobile_sip'@'localhost' IDENTIFIED BY '<app-password>';
CREATE USER IF NOT EXISTS 'xmobile_sip'@'%' IDENTIFIED BY '<app-password>';
CREATE USER IF NOT EXISTS 'flexisip'@'localhost' IDENTIFIED BY '<flexisip-password>';
CREATE USER IF NOT EXISTS 'flexisip'@'%' IDENTIFIED BY '<flexisip-password>';
GRANT SELECT, INSERT, UPDATE, DELETE ON xmobile_sip.* TO 'xmobile_sip'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON xmobile_sip.* TO 'xmobile_sip'@'%';
GRANT SELECT ON xmobile_sip.accounts TO 'flexisip'@'localhost';
GRANT SELECT ON xmobile_sip.accounts TO 'flexisip'@'%';
FLUSH PRIVILEGES;
SQL
```

Схема (сокращённо):

```bash
sudo mysql xmobile_sip <<'SQL'
CREATE TABLE IF NOT EXISTS accounts (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  domain VARCHAR(253) NOT NULL,
  login VARCHAR(128) NOT NULL,
  password VARCHAR(128) NOT NULL,
  algorithm VARCHAR(16) NOT NULL DEFAULT 'MD5',
  role ENUM('subscriber','admin') NOT NULL DEFAULT 'subscriber',
  owner_id BIGINT UNSIGNED NULL,
  can_create_admins TINYINT(1) NOT NULL DEFAULT 0,
  can_grant_admin_create TINYINT(1) NOT NULL DEFAULT 0,
  subscriber_quota INT UNSIGNED NULL,
  comment VARCHAR(512) NOT NULL DEFAULT '',
  activated TINYINT(1) NOT NULL DEFAULT 1,
  deleted_at DATETIME(3) NULL,
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3) ON UPDATE CURRENT_TIMESTAMP(3),
  PRIMARY KEY (id),
  UNIQUE KEY uq_login_domain (login, domain),
  KEY idx_owner (owner_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS admin_sessions (
  token CHAR(64) NOT NULL,
  account_id BIGINT UNSIGNED NOT NULL,
  expires_at DATETIME(3) NOT NULL,
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  PRIMARY KEY (token),
  KEY idx_account (account_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
SQL
```

Проверка:

```bash
mysql -u xmobile_sip -p'<app-password>' -e "SHOW TABLES;" xmobile_sip
```

Root-admin и абонентов создайте SQL (HA1 = `MD5(login:domain:password)`) или позже через Admin API.

### Шаг 3: Redis (Registrar)

```bash
sudo docker run -d --name xmobile-redis --restart unless-stopped \
  -p 6379:6379 redis:7
```

Проверка:

```bash
redis-cli ping
# → PONG
```

### Шаг 4: Flexisip proxy

Подготовьте `flexisip.conf` (минимум: SOCI → MySQL, Registrar → Redis, `fork-late=true`, MediaRelay, `cache-expire=0`, `max-expires=31536000`, GRUU). Пример запуска контейнера:

```bash
sudo docker run -d --name xmobile-flexisip --restart unless-stopped --network host \
  -v /etc/flexisip/flexisip.conf:/etc/flexisip/flexisip.conf:ro \
  -v /etc/flexisip/tls:/etc/flexisip/tls:ro \
  <flexisip-image:2.6.x>
```

Порты при host network: `5060/tcp`, `5061/tcp`, RTP MediaRelay `10000-20000/udp`. Образ pin **2.6.x**.

В `flexisip.conf` обязательно (фрагменты):

```ini
[module::Authentication]
db-implementation=soci
soci-backend=mysql
soci-connection-string=db=xmobile_sip user=flexisip password='<flexisip-password>' host=127.0.0.1 port=3306
soci-password-request=SELECT password, algorithm FROM accounts WHERE login = :id AND domain = :domain AND activated = 1 AND deleted_at IS NULL
cache-expire=0
filter=request.method == 'REGISTER'

[module::Registrar]
db-implementation=redis
max-expires=31536000
enable-gruu=true
unique-id-parameters=+sip.instance

[module::Router]
fork-late=true
parent-domain-fallback=false

[module::MediaRelay]
enabled=true
sdp-port-range-min=10000
sdp-port-range-max=20000
```

Проверка:

```bash
sudo docker logs xmobile-flexisip 2>&1 | tail -n 50
# ожидать старт Agent / Listening, без fatal SOCI
```

### Шаг 5: Coturn

```bash
sudo apt install -y coturn
```

В `/etc/turnserver.conf` (идея):

```text
listening-port=3478
external-ip=<public-ip>
# lab NAT: external-ip=<public-ip>/<private-ip>
min-port=49152
max-port=49252
no-cli
# lab: no-auth; prod — use-auth-secret
```

```bash
sudo systemctl enable --now coturn
```

Проверка:

```bash
ss -ulnp | grep 3478
# в каталоге домена: turn_enabled=true
```

### Шаг 6: xmobile-admin

```bash
git clone https://github.com/solplatform/xmobile-admin.git
cd xmobile-admin
go build -o xmobile-admin ./cmd/server
sudo install -d -m 755 /opt/xmobile/admin
sudo install -m 755 xmobile-admin /opt/xmobile/admin/xmobile-admin
```

Env (пример `/etc/xmobile/xmobile-admin.env`):

```bash
LISTEN=:8092
MYSQL_DSN=xmobile_sip:<app-password>@tcp(127.0.0.1:3306)/xmobile_sip?parseTime=true&loc=UTC
GEO_DB_PATH=/opt/xmobile/admin/geo/SxGeoCity.dat
# TLS_CERT_FILE=…  TLS_KEY_FILE=…  (SAN=domain)
```

Systemd unit — `ExecStart=/opt/xmobile/admin/xmobile-admin`, `EnvironmentFile=…`, user `xmobile`, `Restart=on-failure`.

```bash
sudo systemctl enable --now xmobile-admin
```

Проверка:

```bash
curl -fsS http://PLACEHOLDER_ADMIN_HOST/health
```

### Шаг 7: Push (FCM) — JSON в tmpfs

Ключ **не** на постоянный диск: при boot — fetch в `/dev/shm`, затем Flexisip.

```bash
# после того как Admin и каталог отдают firebase-key:
DOMAIN=<domain>
TARGET=/dev/shm/firebase-service-account.json
curl -sf -m 10 -H "X-Access-Hash: <hash>" \
  "${ADMIN_URL}/internal/firebase-key?domain=${DOMAIN}" -o "$TARGET"
chmod 600 "$TARGET"
test -s "$TARGET" && echo ok
```

Oneshot `flexisip-fetch-firebase.service` с `Requires=` до старта Flexisip. В `flexisip.conf`:

```ini
[module::PushNotification]
enabled=true
firebase=true
firebase-service-accounts=<project-number>:/dev/shm/firebase-service-account.json
```

На хосте: `pip3 install google-auth`. Docker-Flexisip: bind-mount файла из `/dev/shm`.

Проверка:

```bash
test -s /dev/shm/firebase-service-account.json && echo ok
```

### Шаг 8: Каталог и дымовая проверка портов

В каталоге для `<domain>`: `primary_external_ip`, `turn_enabled=true`, `lime_server_url`, `ours/active`.

```bash
ss -tlnp | grep -E '5060|5061|8092' || true
ss -ulnp | grep -E '3478|5060' || true
sudo docker ps --format '{{.Names}} {{.Status}}' | grep -E 'flexisip|redis' || true
```

### После установки проверь

```bash
curl -fsS http://PLACEHOLDER_ADMIN_HOST/health
redis-cli ping
mysql -u flexisip -p'<flexisip-password>' -e "SELECT COUNT(*) FROM accounts;" xmobile_sip
test -s /dev/shm/firebase-service-account.json && echo firebase_ok
ss -tlnp | grep -E '5060|5061|8092'
```

Дальше: REGISTER с клиента (Domain = имя каталога, Proxy пусто) → same-domain звонок → swipe+push.
