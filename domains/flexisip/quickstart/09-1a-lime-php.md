Step 9: LIME — PHP and directories

```bash
sudo apt-get update -qq && sudo apt-get install -y php-fpm php-mysql
for s in php8.5-fpm php8.4-fpm php8.3-fpm php-fpm; do sudo systemctl enable --now $s 2>/dev/null && break || true; done
ls /run/php/php*-fpm.sock /run/php/php-fpm.sock 2>/dev/null | head -1
sudo mkdir -p /var/www/xmobile-lime/lime-server /etc/xmobile-lime /var/opt/belledonne-communications/log/lime-server /var/log/xmobile-lime /var/www/certbot
```
