Шаг 2: Создание пользователей (CREATE USER)

```bash
sudo mysql <<'SQL'
CREATE USER IF NOT EXISTS 'xmobile_sip'@'localhost' IDENTIFIED BY '<flexisip-password>';
CREATE USER IF NOT EXISTS 'xmobile_sip'@'%' IDENTIFIED BY '<flexisip-password>';
CREATE USER IF NOT EXISTS 'flexisip'@'localhost' IDENTIFIED BY '<flexisip-password>';
CREATE USER IF NOT EXISTS 'flexisip'@'%' IDENTIFIED BY '<flexisip-password>';
SQL
```
