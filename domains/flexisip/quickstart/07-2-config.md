Шаг 7: Настройка Flexisip

```bash
PROJECT_NUMBER=$(python3 /tmp/fb-project-number.py)
sudo tee -a /etc/flexisip/flexisip.conf >/dev/null <<EOF

[module::PushNotification]
enabled=true
firebase=true
firebase-service-accounts=$PROJECT_NUMBER:/dev/shm/firebase-service-account.json
EOF
sudo docker restart xmobile-flexisip
```
