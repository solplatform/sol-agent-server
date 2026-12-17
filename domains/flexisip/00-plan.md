# Flexisip Installation Plan — 8 Steps

Installation plan step by step. List of steps with checkCommand.
1. Подготовка сервера: Docker, Go | `command -v docker`
2. MySQL: БД, пользователи, таблицы | `mysql --version`
3. Redis (Registrar) | `redis-cli ping`
4. Flexisip proxy + TLS | `docker ps | grep xmobile-flexisip`
5. Coturn (STUN/TURN) | `pgrep -x turnserver`
6. xmobile-admin + Geo БД | `curl -sf http://PLACEHOLDER_ADMIN_HOST/health`
7. Push (FCM) | `test -s /dev/shm/firebase-service-account.json`
8. Каталог + проверка портов | `curl -sf https://<catalog>/v1/resolve?domain=<domain>`
