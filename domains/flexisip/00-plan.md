# Flexisip

1. Docker | `command -v docker`
2. DB | `sudo mysql -Nse 'SHOW TABLES FROM xmobile_sip' | grep -q accounts`
3. Redis | `redis-cli ping`
4. Flex | `sudo docker ps -q -f name=xmobile-flexisip -f status=running | grep .`
5. TURN | `pgrep -x turnserver`
6. Adm | `curl -sf http://PLACEHOLDER_ADMIN_HOST/health && [ -f /opt/xmobile/admin/.admin_created ]`
7. Push | `test -s /dev/shm/firebase-service-account.json && sudo docker ps -q -f name=xmobile-flexisip -f status=running | grep . && sudo grep -q firebase-service /etc/flexisip/flexisip.conf`
8. Net | `ss -tlnp | grep -qE ':(5060|5061|8092)'`
