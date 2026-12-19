# Flexisip

1. Docker | `command -v docker`
2. DB | `sudo mysql -Nse 'SELECT 1 FROM xmobile_sip.accounts'`
3. Redis | `redis-cli ping`
4. Flex | `sudo docker top xmobile-flexisip >/dev/null`
5. TURN | `pgrep -x turnserver >/dev/null && sudo grep -q 'solagent-mode: <server-mode>' /etc/turnserver.conf`
6. Adm | `curl -skf https://PLACEHOLDER_ADMIN_HOST/health >/dev/null`
7. Push | `test -s /dev/shm/firebase-service-account.json`
8. Net | `test -f /etc/xmobile/.net_configured && sudo ufw status 2>/dev/null | grep -q ' active' && getent ahostsv4 <domain> >/dev/null`
