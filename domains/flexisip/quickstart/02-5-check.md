Step 2: Verification

```bash
mysql -u xmobile_sip -p'<flexisip-password>' -e "SHOW TABLES;" xmobile_sip
```

Create root-admin and subscriber accounts via SQL (HA1 = `MD5(login:domain:password)`) or later through the Admin API.
