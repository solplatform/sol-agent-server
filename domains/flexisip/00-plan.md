# Flex
1. Docker|`command -v docker && docker compose version && command -v go && command -v php && command -v mysql && command -v redis-cli && test -x /usr/sbin/nginx`
2. DB|`sudo mysql -Nse 'SELECT 1 FROM accounts' xmobile_sip`
3. Redis|`redis-cli ping&&redis-cli info persistence|grep -q aof_enabled:1`
4. Flex|`sudo docker top xmobile-flexisip`
5. TURN|`pgrep turnserver&&sudo grep -q 'solagent-mode: <server-mode>' /etc/turnserver.conf`
6. Adm|`curl -skf https://PLACEHOLDER_ADMIN_HOST/health`
7. Push|`test -s /dev/shm/firebase-service-account.json`
8. Net|`command -v ufw >/dev/null 2>&1 && sudo ufw status|grep -qw active && getent hosts <domain>`
9. Chat|`ss -tln|grep -q 6064&&curl -s -d '' -w %{http_code} https://<domain>/lime-server/lime-server.php|grep 401`
