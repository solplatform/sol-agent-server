Шаг 9: LIME — логи 2 суток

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
