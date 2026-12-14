# Шаг 2: MySQL — БД и пользователи

Installation step 2 of 8 for Flexisip exchange node: MySQL database and users. This is step 2 of 8. Installation plan step by step.
Создание базы `xmobile_sip`, пользователей и таблиц.

## Установка MySQL / MariaDB

> **Примечание:** Если MySQL/MariaDB уже установлен — не переустанавливайте. Проверьте `systemctl is-active mysql` (или `mariadb`). Если не установлен — выполните установку.

### Вариант A: MySQL

```bash
sudo apt install -y mysql-server
sudo systemctl enable --now mysql
```

### Вариант B: MariaDB (альтернатива)

Если `mysql-server` не ставится (например, `E: Unable to locate package` на некоторых Ubuntu-образах) — установите MariaDB (полностью совместим с Flexisip и xmobile-admin):

```bash
sudo apt install -y mariadb-server
sudo systemctl enable --now mariadb
```

### Проверка

```bash
systemctl is-active mysql 2>/dev/null || systemctl is-active mariadb 2>/dev/null
```

Exit code 0 — сервис активен, база готова к настройке.

## Создание базы

```bash
sudo mysql -e "CREATE DATABASE IF NOT EXISTS xmobile_sip CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
```

## Создание пользователей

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

## Создание таблиц

### accounts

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
SQL
```

### admin_sessions

```bash
sudo mysql xmobile_sip <<'SQL'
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

## Проверка

```bash
mysql -u xmobile_sip -p'<app-password>' -e "SHOW TABLES;" xmobile_sip
```

Root-admin и абонентов создайте SQL (HA1 = `MD5(login:domain:password)`) или позже через Admin API.

## checkCommand (installer)

```bash
systemctl is-active --quiet mysql 2>/dev/null || systemctl is-active --quiet mariadb 2>/dev/null
```

Exit code 0 — MySQL/MariaDB активен, шаг можно пропустить.

> **Примечание:** Если MySQL/MariaDB уже установлен — не переустанавливайте. Проверьте `systemctl is-active mysql` (или `mariadb`). Если не установлен — `apt install mysql-server` (или `mariadb-server`), затем `systemctl enable --now`.
