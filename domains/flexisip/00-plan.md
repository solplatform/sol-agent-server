# Flexisip

1. Docker|`command -v docker`
2. DB|`sudo mysql -Nse 'SELECT 1 FROM accounts' xmobile_sip`
3. Redis|`redis-cli ping`
4. Flex|`sudo docker top xmobile-flexisip`
5. TURN|`pgrep -x turnserver&&sudo grep -q 'solagent-mode: <server-mode>' /etc/turnserver.conf`
6. Adm|`curl -skf https://PLACEHOLDER_ADMIN_HOST/health`
7. Push|`test -s /dev/shm/firebase-service-account.json`
8. Net|`sudo ufw status|grep -q active&&getent ahostsv4 <domain>`
9. Chat|`ss -tln|grep -q :6064&&curl -sk -X POST -H 'From: <sip:a@<domain>>' -w %{http_code} https://<domain>/lime-server/lime-server.php|grep -q 401`
