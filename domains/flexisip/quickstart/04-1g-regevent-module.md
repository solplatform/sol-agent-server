Шаг 4: Модуль RegEvent

```bash
sudo tee -a /etc/flexisip/flexisip.conf >/dev/null <<'EOF'

[module::RegEvent]
enabled=true
filter=request.uri.domain in '<domain>'
regevent-server=sip:127.0.0.1:6065;transport=tcp
EOF
```

`RegEvent` отвечает на `SUBSCRIBE event:reg` (проверка регистрации вызывающего антиспамом PLACEHOLDER_PROD_SERVER). Без него SUBSCRIBE возвращает 489, и входящий INVITE получает 403 Caller not registered.