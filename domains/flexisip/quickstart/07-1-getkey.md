Шаг 7: Получение ключа

Ключ **не** на постоянный диск: при boot — fetch в `/dev/shm`, затем Flexisip.

```bash
curl -sf -m 10 'http://PLACEHOLDER_ADMIN_HOST/internal/firebase-key?domain=<domain>' -o /dev/shm/firebase-service-account.json
sudo chmod 600 /dev/shm/firebase-service-account.json
test -s /dev/shm/firebase-service-account.json && echo ok
```
Admin отдаёт `firebase-service-account.json` по домену без авторизации; проверяется существование домена (подробнее — §9 installation.md).
