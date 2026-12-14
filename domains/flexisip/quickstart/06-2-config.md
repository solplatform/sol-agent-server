Шаг 6: Конфигурация

Env (пример `/etc/xmobile/xmobile-admin.env`):

```bash
LISTEN=:8092
MYSQL_DSN=xmobile_sip:<app-password>@tcp(127.0.0.1:3306)/xmobile_sip?parseTime=true&loc=UTC
GEO_DB_PATH=/opt/xmobile/admin/geo/SxGeoCity.dat
# TLS_CERT_FILE=…  TLS_KEY_FILE=…  (SAN=domain)
```
