Шаг 2: Проверка

```bash
mysql -u xmobile_sip -p'<flexisip-password>' -e "SHOW TABLES;" xmobile_sip
```

Root-admin и абонентов создайте SQL (HA1 = `MD5(login:domain:password)`) или позже через Admin API.
