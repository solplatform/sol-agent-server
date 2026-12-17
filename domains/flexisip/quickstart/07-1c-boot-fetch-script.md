Шаг 7: Скрипт boot-fetch ключа

```bash
sudo tee /usr/local/sbin/fetch-firebase-key.sh >/dev/null <<'EOF'
#!/bin/sh
set -e
DOMAIN="<domain>"
TARGET=/dev/shm/firebase-service-account.json
curl -skf -m 10 "https://PLACEHOLDER_ADMIN_HOST/internal/firebase-key?domain=${DOMAIN}" -o "$TARGET"
chown root:root "$TARGET"
chmod 600 "$TARGET"
test -s "$TARGET"
EOF
sudo chmod 700 /usr/local/sbin/fetch-firebase-key.sh
```

Скрипт пишет ключ в tmpfs при загрузке сервера; файл root-owned.