# Flexisip Plan — 8 Steps

Plan: 8 steps with checkCommand.
1. Сервер: Docker, Go | `command -v docker`
2. MySQL | `sudo mysql -e 'SHOW TABLES FROM xmobile_sip' 2>/dev/null | grep -q accounts`
3. Redis (Registrar) | `redis-cli ping`
4. Flexisip proxy + TLS | `docker ps | grep xmobile-flexisip`
5. Coturn | `pgrep -x turnserver`
6. xmobile-admin + Geo | `curl -sf http://PLACEHOLDER_ADMIN_HOST/health && test -f /opt/xmobile/admin/.admin_created`
7. Push (FCM) | `test -s /dev/shm/firebase-service-account.json`
8. Порты | `ss -tlnp | grep -qE ':(5060|5061|8092)'`
