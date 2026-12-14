Шаг 2: Создание пользователей (GRANT)

```bash
sudo mysql <<'SQL'
GRANT SELECT, INSERT, UPDATE, DELETE ON xmobile_sip.* TO 'xmobile_sip'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE ON xmobile_sip.* TO 'xmobile_sip'@'%';
GRANT SELECT ON xmobile_sip.accounts TO 'flexisip'@'localhost';
GRANT SELECT ON xmobile_sip.accounts TO 'flexisip'@'%';
FLUSH PRIVILEGES;
SQL
```
