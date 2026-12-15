# Flexisip Installation Plan — 10 Steps

List of steps for Flexisip installation. Installation plan step by step.
1. Сервер | `command -v docker`
2. Go | `go version`
3. MySQL | `mysql --version`
4. Redis | `redis-cli ping`
5. Flexisip proxy | `docker ps | grep xmobile`
6. Coturn | `coturn -v`
7. xmobile-admin | `curl -sf PLACEHOLDER_ADMIN_HOST/health`
8. Geo БД | `test -s /opt/xmobile/admin/geo/SxGeoCity.dat`
9. Push | `test -s /dev/shm/firebase-service-account.json`
10. Каталог | `curl -sf <catalog>/v1/resolve?domain=<domain>`