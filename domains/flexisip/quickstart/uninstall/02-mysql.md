Шаг 2: Удаление — база и пользователи MySQL

```bash
sudo mysql <<'SQL'
DROP DATABASE IF EXISTS xmobile_sip;
DROP USER IF EXISTS 'xmobile_sip'@'localhost';
DROP USER IF EXISTS 'xmobile_sip'@'%';
DROP USER IF EXISTS 'flexisip'@'localhost';
DROP USER IF EXISTS 'flexisip'@'%';
FLUSH PRIVILEGES;
SQL
```
