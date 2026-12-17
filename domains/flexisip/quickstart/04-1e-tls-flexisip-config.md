Шаг 4: TLS в flexisip.conf

Дописать в `/etc/flexisip/flexisip.conf`:

```bash
sudo tee -a /etc/flexisip/flexisip.conf >/dev/null <<'EOF'

[global]
tls-certificates-file=/etc/flexisip/tls/fullchain.pem
tls-certificates-private-key=/etc/flexisip/tls/privkey.pem
tls-required=true

[module::Transports::5061]
protocol=tls
port=5061
bind=0.0.0.0
transport=tls
EOF
```

Пути — внутри контейнера (том `/etc/flexisip/tls:/etc/flexisip/tls:ro`, см. `04-2-run.md`).
Подробнее — §19 installation.md.