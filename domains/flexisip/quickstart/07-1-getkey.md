Шаг 7: Получение ключа

Ключ **не** на постоянный диск: при boot — fetch в `/dev/shm`, затем Flexisip.

```bash
# после того как Admin и каталог отдают firebase-key:
DOMAIN=<domain>
TARGET=/dev/shm/firebase-service-account.json
curl -sf -m 10 -H "X-Access-Hash: <hash>" \
  "${ADMIN_URL}/internal/firebase-key?domain=${DOMAIN}" -o "$TARGET"
chmod 600 "$TARGET"
test -s "$TARGET" && echo ok
```
