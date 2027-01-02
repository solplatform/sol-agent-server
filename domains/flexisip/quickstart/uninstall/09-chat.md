Step 9: Uninstall — Conference and LIME

```bash
sudo docker rm -f xmobile-flexisip-conference 2>/dev/null || true
sudo rm -rf /var/lib/xmobile/flexisip-conference /var/log/xmobile/flexisip-conference /etc/xmobile/flexisip-conference.conf /var/www/xmobile-lime /etc/xmobile-lime /var/opt/belledonne-communications/log/lime-server /etc/nginx/sites-enabled/lime-* /etc/nginx/sites-available/lime-*
sudo mysql -e "DROP DATABASE IF EXISTS lime; DROP USER IF EXISTS 'lime'@'localhost'; FLUSH PRIVILEGES;" 2>/dev/null || true
sudo nginx -t && sudo systemctl reload nginx 2>/dev/null || true
```
