Step 9: LIME — nginx vhost (3/5)

```bash
sudo tee -a /etc/nginx/sites-available/lime-<domain>.conf >/dev/null <<'EOF'
    root /var/www/xmobile-lime;
    index lime-server.php;
    access_log /var/log/nginx/lime.access.log;
    error_log /var/log/nginx/lime.error.log;
    location /lime-server/ { try_files $uri $uri/ /lime-server.php; }
    location ~ "^/lime-server/.*\.php(;maddr=[^/]+)?$" {
        include fastcgi.conf;
        fastcgi_pass unix:/run/php/php-fpm.sock;
EOF
```
