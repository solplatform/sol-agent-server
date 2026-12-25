# Flexisip — диагностика

- Порты 5060/5061/8092: `ss -tlnp | grep -E '5060|5061|8092'`
- Не стартует: `docker logs --tail 50 xmobile-flexisip`
- Admin: `curl -kfsS https://PLACEHOLDER_ADMIN_HOST/health`
- Нет звонков: `docker logs xmobile-flexisip | grep -E 'REGISTER|INVITE|ERROR'`
- Группа 404 (`No contact found` conference-focus): `redis-cli HLEN 'fs:conference-focus@<domain>'`=0 → `docker restart xmobile-flexisip-conference`
- Нет регистраций после рестарта Redis: `redis-cli ttl 'fs:<user>@<domain>'` пусто → Redis без volume (шаг 3)
- Redis: `redis-cli ping; mysqladmin ping`; TLS: `/usr/sbin/nginx -t` (nginx лежит в `/usr/sbin`, которого нет в PATH non-root SSH — звать по полному пути или через `sudo`)
- Flexisip `Restarting`, в логах `failed to open firebase service account file: /dev/shm/firebase-service-account.json`: ключ не создан на boot (гонка fetch-юнита с admin) → `sudo systemctl start flexisip-fetch-firebase.service` (ретраи + `docker restart xmobile-flexisip`); проверить `test -s /dev/shm/firebase-service-account.json`, `systemctl status flexisip-fetch-firebase.service`