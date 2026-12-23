Шаг 4: Конфигурация (Registrar)

Дописать в `/etc/flexisip/flexisip.conf`:

```bash
sudo tee -a /etc/flexisip/flexisip.conf >/dev/null <<'EOF'

[module::Registrar]
enabled=true
reg-domains=<domain>
db-implementation=redis
redis-server-domain=127.0.0.1
redis-server-port=6379
max-expires=31536000
min-expires=60
max-contacts-by-aor=1
max-contacts-per-registration=1
enable-gruu=true
unique-id-parameters=+sip.instance
EOF
```

`max-expires=31536000` (год) — только с персистентным Redis (шаг 3): иначе рестарт теряет bindings, а клиент не перерегистрируется год.
