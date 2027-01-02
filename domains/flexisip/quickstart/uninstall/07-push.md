Step 7: Uninstall — Push (FCM)

```bash
sudo systemctl disable --now flexisip-fetch-firebase.service 2>/dev/null || true
sudo rm -f /etc/systemd/system/flexisip-fetch-firebase.service /usr/local/sbin/fetch-firebase-key.sh /dev/shm/firebase-service-account.json
sudo systemctl daemon-reload
sudo sed -i '/^\[module::PushNotification\]/,/^$/d' /etc/flexisip/flexisip.conf 2>/dev/null || true
sudo docker restart xmobile-flexisip 2>/dev/null || true
```
