Шаг 7: Настройка Flexisip

Oneshot `flexisip-fetch-firebase.service` с `Requires=` до старта Flexisip (юнит — §9 installation.md).

Дописать в `/etc/flexisip/flexisip.conf`:

```bash
sudo tee -a /etc/flexisip/flexisip.conf >/dev/null <<'EOF'

[module::PushNotification]
enabled=true
firebase=true
firebase-service-accounts=<project-number>:/dev/shm/firebase-service-account.json
EOF
sudo docker restart xmobile-flexisip
```

На хосте: `pip3 install google-auth`. Docker-Flexisip: bind-mount файла из `/dev/shm`.
