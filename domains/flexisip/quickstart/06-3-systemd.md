Шаг 6: Systemd unit

```bash
sudo tee /etc/systemd/system/xmobile-admin.service >/dev/null <<'EOF'
[Unit]
Description=xmobile-admin
After=network-online.target mysql.service
[Service]
User=xmobile
EnvironmentFile=/etc/xmobile/xmobile-admin.env
ExecStart=/opt/xmobile/admin/xmobile-admin
Restart=on-failure
[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable --now xmobile-admin
```
