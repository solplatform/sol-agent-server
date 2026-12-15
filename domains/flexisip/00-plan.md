# Flexisip Installation Plan — List of Steps

1. Подготовка сервера | checkCommand: `command -v docker`
2. MySQL | checkCommand: `systemctl is-active mysql`
3. Redis | checkCommand: `redis-cli ping`
4. Flexisip proxy | checkCommand: `docker ps | grep xmobile-flexisip`
5. Coturn | checkCommand: `systemctl is-active coturn`
6. xmobile-admin | checkCommand: `curl -sf http://PLACEHOLDER_ADMIN_HOST/health`
7. Push FCM | checkCommand: `test -s /dev/shm/firebase-service-account.json`
8. Каталог | checkCommand: `curl -sf https://<catalog>/v1/resolve?domain=<domain>`
