Шаг 4: TLS в flexisip.conf

Дописать в `/etc/flexisip/flexisip.conf`:

```bash
sudo tee -a /etc/flexisip/flexisip.conf >/dev/null <<'EOF'

[global]
transports=sip:* sips:*
tls-certificates-file=/etc/flexisip/tls/fullchain.pem
tls-certificates-private-key=/etc/flexisip/tls/privkey.pem
EOF
```

Пути — внутри контейнера (том `/etc/flexisip/tls:/etc/flexisip/tls:ro`, см. `04-2-run.md`).
Подробнее — §19 installation.md.
