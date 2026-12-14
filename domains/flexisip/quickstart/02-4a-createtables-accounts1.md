Шаг 2: Создание таблиц (accounts, часть 1)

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
SQL
```
