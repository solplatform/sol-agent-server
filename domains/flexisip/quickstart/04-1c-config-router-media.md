Шаг 4: Конфигурация (Router + MediaRelay + TLS)

Дописать в `/etc/flexisip/flexisip.conf`:

```bash
sudo tee -a /etc/flexisip/flexisip.conf >/dev/null <<'EOF'

[module::Router]
fork-late=true
parent-domain-fallback=false

[module::MediaRelay]
enabled=true
sdp-port-range-min=10000
sdp-port-range-max=20000
EOF
```
TLS-сертификаты — в `/etc/flexisip/tls/` (шаг 4.1).
