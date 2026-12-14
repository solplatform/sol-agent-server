# Шаг 6: xmobile-admin

Installation step 6 of 8 for Flexisip exchange node: xmobile-admin server. This is step 6 of 8. Installation plan step by step.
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
curl -sf http://PLACEHOLDER_ADMIN_HOST/health >/dev/null 2>&1
```

Exit code 0 — Admin отвечает HTTP 200, шаг можно пропустить.

> **Примечание:** Если xmobile-admin уже собран и запущен — не пересобирайте; проверьте версию (`xmobile-admin --version` или `/health`):
> ```bash
> curl -s http://PLACEHOLDER_ADMIN_HOST/health | python3 -m json.tool
> ```
