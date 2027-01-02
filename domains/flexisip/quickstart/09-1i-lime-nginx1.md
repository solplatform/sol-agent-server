Step 9: LIME — nginx vhost (1/5)

```bash
sudo tee /etc/nginx/sites-available/lime-<domain>.conf >/dev/null <<'EOF'
server {
    listen 80;
    listen [::]:80;
    server_name <domain>;
    location ^~ /.well-known/acme-challenge/ {
        root /var/www/certbot;
        allow all;
        default_type "text/plain";
        try_files $uri =404;
    }
    location /lime-server/ { return 301 https://$host$request_uri; }
    location / { return 404; }
}
EOF
```
