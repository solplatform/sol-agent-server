# Шаг 6: xmobile-admin

Сборка и запуск Admin-сервера (CRUD абонентов, квоты, Geo).

## Сборка

```bash
git clone https://github.com/solplatform/xmobile-admin.git
cd xmobile-admin
go build -o xmobile-admin ./cmd/server
sudo install -d -m 755 /opt/xmobile/admin
sudo install -m 755 xmobile-admin /opt/xmobile/admin/xmobile-admin
```

## Конфигурация

Env (пример `/etc/xmobile/xmobile-admin.env`):

```bash
LISTEN=:8092
MYSQL_DSN=xmobile_sip:<app-password>@tcp(127.0.0.1:3306)/xmobile_sip?parseTime=true&loc=UTC
GEO_DB_PATH=/opt/xmobile/admin/geo/SxGeoCity.dat
# TLS_CERT_FILE=…  TLS_KEY_FILE=…  (SAN=domain)
```

## Systemd unit

- `ExecStart=/opt/xmobile/admin/xmobile-admin`
- `EnvironmentFile=…`
- User: `xmobile`
- `Restart=on-failure`

```bash
sudo systemctl enable --now xmobile-admin
```

## Проверка

```bash
curl -fsS http://PLACEHOLDER_ADMIN_HOST/health
```

## checkCommand (installer)

```bash
curl -s http://PLACEHOLDER_ADMIN_HOST/health
```

Exit code 0 — Admin отвечает, шаг можно пропустить.
