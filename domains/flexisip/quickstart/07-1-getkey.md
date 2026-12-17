Шаг 7: Получение ключа

Ключ **не** на постоянный диск: fetch в `/dev/shm`, затем Flexisip. Файл root-owned, иначе systemd-logind (`RemoveIPC`) удалит его при завершении сессии пользователя.

```bash
sudo curl -skf -m 10 'https://PLACEHOLDER_ADMIN_HOST/internal/firebase-key?domain=<domain>' -o /dev/shm/firebase-service-account.json
sudo chown root:root /dev/shm/firebase-service-account.json
sudo chmod 600 /dev/shm/firebase-service-account.json
sudo test -s /dev/shm/firebase-service-account.json && echo ok
```
Admin отдаёт JSON по домену без авторизации (подробнее — §9 installation.md).
