Шаг 7: Получение ключа

Ключ **не** на постоянный диск: при boot — fetch в `/dev/shm`, затем Flexisip.

```bash
curl -sf -m 10 -H 'X-Access-Hash: <hash>' 'http://PLACEHOLDER_ADMIN_HOST/internal/firebase-key?domain=<domain>' -o /dev/shm/firebase-service-account.json
sudo chmod 600 /dev/shm/firebase-service-account.json
test -s /dev/shm/firebase-service-account.json && echo ok
```
`<hash>` — `X-Access-Hash` из register-env узла; для внешнего Admin URL замените `PLACEHOLDER_ADMIN_HOST` (подробнее — §9 installation.md).
