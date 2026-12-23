Шаг 9: LIME — база данных MySQL

```bash
sudo mysql <<'SQL'
CREATE DATABASE IF NOT EXISTS lime CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'lime'@'localhost' IDENTIFIED BY '<flexisip-password>';
ALTER USER 'lime'@'localhost' IDENTIFIED BY '<flexisip-password>';
GRANT ALL PRIVILEGES ON lime.* TO 'lime'@'localhost';
GRANT SELECT ON xmobile_sip.accounts TO 'lime'@'localhost';
FLUSH PRIVILEGES;
SQL
```
