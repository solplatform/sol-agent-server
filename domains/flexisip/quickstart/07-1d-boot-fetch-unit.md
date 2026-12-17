Шаг 7: Systemd unit boot-fetch ключа

```bash
sudo tee /etc/systemd/system/flexisip-fetch-firebase.service >/dev/null <<'EOF'
[Unit]
Description=Fetch FCM service account into tmpfs
After=network-online.target xmobile-admin.service
Wants=network-online.target
[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/local/sbin/fetch-firebase-key.sh
[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable --now flexisip-fetch-firebase.service
```

После reboot ключ восстанавливается до старта Flexisip.