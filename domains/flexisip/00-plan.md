# Flexisip

1. Docker | `command -v docker`
2. DB | `sudo mysql -Nse 'SELECT 1 FROM xmobile_sip.accounts LIMIT 1'`
3. Redis | `redis-cli ping`
4. Flex | `sudo docker top xmobile-flexisip >/dev/null`
5. TURN | `pgrep -x turnserver`
6. Adm | `curl -skf https://PLACEHOLDER_ADMIN_HOST/v1/admin/login -d '{"domain":"<domain>","login":"admin","password":"<admin-password>"}' | grep -q token`
7. Push | `test -s /dev/shm/firebase-service-account.json && sudo docker top xmobile-flexisip >/dev/null && sudo grep -q firebase-service /etc/flexisip/flexisip.conf`
8. Net | `ss -tlnp | grep -qE ':(5060|5061|8092)'`
