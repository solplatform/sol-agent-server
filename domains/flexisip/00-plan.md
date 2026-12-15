# Flexisip Installation Plan — 11 Steps

List of steps for Flexisip installation. Installation plan step by step.
1. Сервер | `command -v docker`
2. Go | `go version`
3. MySQL | `mysql --version`
4. Redis | `redis-cli ping`
5. TLS-сертификат | `test -s /etc/letsencrypt/live/<domain>/fullchain.pem`
6. Flexisip proxy | `docker ps | grep xmobile`
7. Coturn | `coturn -v`
8. xmobile-admin | `curl -sf PLACEHOLDER_ADMIN_HOST/health`
9. Geo БД | `test -s /opt/xmobile/admin/geo/SxGeoCity.dat`
10. Push | `test -s /dev/shm/firebase-service-account.json`
11. Каталог | `curl -sf <catalog>/v1/resolve?domain=<domain>`
