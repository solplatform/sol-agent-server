Шаг 6: Конфигурация

Env-файл `/etc/xmobile/xmobile-admin.env`:

```bash
sudo mkdir -p /etc/xmobile
sudo tee /etc/xmobile/xmobile-admin.env >/dev/null <<'EOF'
LISTEN=:8092
MYSQL_DSN=xmobile_sip:<flexisip-password>@tcp(127.0.0.1:3306)/xmobile_sip?parseTime=true&loc=UTC
GEO_DB_PATH=/opt/xmobile/admin/geo/SxGeoCity.dat
TLS_CERT_FILE=/etc/flexisip/tls/fullchain.pem
TLS_KEY_FILE=/etc/flexisip/tls/privkey.pem
EOF
sudo chmod 600 /etc/xmobile/xmobile-admin.env
```
`<flexisip-password>` — пароль MySQL-пользователей; TLS — те же файлы, что у Flexisip.
