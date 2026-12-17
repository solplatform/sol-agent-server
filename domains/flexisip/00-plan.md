# Flexisip Installation Plan — 8 Steps

Installation plan step by step. List of steps with checkCommand.
1. Сервер: Docker, Go | `command -v docker`
2. MySQL: БД и таблицы | `mysql --version`
3. Redis (Registrar) | `redis-cli ping`
4. Flexisip proxy + TLS | `docker ps | grep xmobile-flexisip`
5. Coturn | `pgrep -x turnserver`
6. xmobile-admin + Geo БД | `curl -sf http://PLACEHOLDER_ADMIN_HOST/health && test -f /opt/xmobile/admin/.admin_created`
7. Push (FCM) | `test -s /dev/shm/firebase-service-account.json`
8. Каталог и порты | `curl -sf https://<catalog>/v1/resolve?domain=<domain>`
