Step 7: Flexisip configuration

```bash
set -euo pipefail
PROJECT_NUMBER=$(sudo python3 /tmp/fb-project-number.py)
test -n "$PROJECT_NUMBER"
sudo sed -i '/^\[module::PushNotification\]/,/^$/d' /etc/flexisip/flexisip.conf || true
sudo tee -a /etc/flexisip/flexisip.conf >/dev/null <<EOF

[module::PushNotification]
enabled=true
firebase=true
firebase-service-accounts=$PROJECT_NUMBER:/dev/shm/firebase-service-account.json
EOF
sudo docker restart xmobile-flexisip
```
