Step 2: Uninstall — MySQL database and users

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
