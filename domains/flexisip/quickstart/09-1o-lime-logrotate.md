Step 9: LIME — logs for 2 days

```bash
sudo tee /etc/logrotate.d/xmobile-lime >/dev/null <<'EOF'
/var/opt/belledonne-communications/log/lime-server/*.log {
    daily
    rotate 2
    maxage 2
    missingok
    notifempty
    copytruncate
    su www-data www-data
}
EOF
```
