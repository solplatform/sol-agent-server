Шаг 4: TLS в flexisip.conf

Дописать в `/etc/flexisip/flexisip.conf`:

```bash
sudo tee -a /etc/flexisip/flexisip.conf >/dev/null <<'EOF'

[global]
log-level=message
syslog-level=error
unique-id=27f7c5a1e9b84d20
keepalive-interval=20
idle-timeout=7200
transports=sip:* sips:*
tls-certificates-file=/etc/flexisip/tls/fullchain.pem
tls-certificates-private-key=/etc/flexisip/tls/privkey.pem
EOF
```

Пути — внутри контейнера (том `/etc/flexisip/tls:/etc/flexisip/tls:ro`, см. `04-2-run.md`).
Подробнее — §19 installation.md.
