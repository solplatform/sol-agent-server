Шаг 7: Настройка Flexisip

Oneshot `flexisip-fetch-firebase.service` с `Requires=` до старта Flexisip.

В `flexisip.conf`:

```ini
[module::PushNotification]
enabled=true
firebase=true
firebase-service-accounts=<project-number>:/dev/shm/firebase-service-account.json
```

На хосте: `pip3 install google-auth`. Docker-Flexisip: bind-mount файла из `/dev/shm`.
