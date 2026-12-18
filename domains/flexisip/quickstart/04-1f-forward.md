Шаг 4: Модуль Forward

```bash
sudo tee -a /etc/flexisip/flexisip.conf >/dev/null <<'EOF'

[module::Forward]
enabled=true
default-transport=tcp
add-path=false
filter=!(request.method == 'SUBSCRIBE' && request.uri.domain contains 'linphone.org')
EOF
```

Без `Forward` Flexisip не отправляет запросы во внешние домены; `default-transport=tcp` и фильтр только для SUBSCRIBE linphone.org.