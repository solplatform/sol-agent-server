Шаг 4: Конфигурация (Router + MediaRelay + TLS)

```ini
[module::Router]
fork-late=true
parent-domain-fallback=false

[module::MediaRelay]
enabled=true
sdp-port-range-min=10000
sdp-port-range-max=20000
```

Подготовьте TLS-сертификаты в `/etc/flexisip/tls/`.
