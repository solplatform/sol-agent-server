Шаг 4: Конфигурация (Registrar)

Дописать в `/etc/flexisip/flexisip.conf`:

```bash
sudo tee -a /etc/flexisip/flexisip.conf >/dev/null <<'EOF'

[module::Registrar]
db-implementation=redis
redis-server-domain=127.0.0.1
max-expires=31536000
enable-gruu=true
unique-id-parameters=+sip.instance
EOF
```
