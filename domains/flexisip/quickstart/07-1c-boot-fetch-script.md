Шаг 7: Скрипт boot-fetch ключа

```bash
sudo tee /usr/local/sbin/fetch-firebase-key.sh >/dev/null <<'EOF'
#!/bin/sh
set -e
DOMAIN="<domain>"
T=/dev/shm/firebase-service-account.json
i=0
until curl -skf -m 5 "https://PLACEHOLDER_ADMIN_HOST/internal/firebase-key?domain=${DOMAIN}" -o "$T.tmp" && [ -s "$T.tmp" ]; do
  i=$((i+1)); [ "$i" -ge 60 ] && exit 1; sleep 2
done
mv "$T.tmp" "$T"; chown root:root "$T"; chmod 600 "$T"
docker restart xmobile-flexisip >/dev/null 2>&1 || true
EOF
sudo chmod 700 /usr/local/sbin/fetch-firebase-key.sh
```

Ретраи ждут admin до 120 с; после ключа — restart Flexisip.
