Шаг 8: Полный чеклист после установки

```bash
curl -kfsS https://PLACEHOLDER_ADMIN_HOST/health
redis-cli ping
mysql -u flexisip -p'<flexisip-password>' -e "SELECT COUNT(*) FROM accounts;" xmobile_sip
test -s /dev/shm/firebase-service-account.json && echo firebase_ok
ss -tlnp | grep -E '5060|5061|8092'
```
