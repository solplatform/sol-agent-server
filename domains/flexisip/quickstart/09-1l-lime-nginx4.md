Step 9: LIME — nginx vhost (4/5)

```bash
sudo tee -a /etc/nginx/sites-available/lime-<domain>.conf >/dev/null <<'EOF'
        fastcgi_param SCRIPT_FILENAME /var/www/xmobile-lime/lime-server/lime-server.php;
        fastcgi_param lime_config_path /etc/xmobile-lime/lime-server.conf;
        fastcgi_param PHP_ADMIN_VALUE "error_reporting=22527";
    }
    location ~ /\. { deny all; }
}
EOF
```
