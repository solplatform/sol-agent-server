Step 6: Systemd unit

```bash
sudo tee /etc/systemd/system/xmobile-admin.service >/dev/null <<'EOF'
[Unit]
Description=xmobile-admin
After=network-online.target mysql.service mariadb.service docker.service
Wants=network-online.target
[Service]
User=xmobile
Group=xmobile
WorkingDirectory=/opt/xmobile/admin
EnvironmentFile=/etc/xmobile/xmobile-admin.env
EnvironmentFile=-/etc/xmobile-dns-register.env
ExecStart=/opt/xmobile/admin/xmobile-admin
Restart=on-failure
[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable --now xmobile-admin
```
