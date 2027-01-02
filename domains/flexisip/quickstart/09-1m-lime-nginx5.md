Step 9: LIME — nginx vhost (5/5): enable

```bash
sudo ln -sfn /etc/nginx/sites-available/lime-<domain>.conf /etc/nginx/sites-enabled/lime-<domain>.conf
if sudo grep -qs '<domain>' /etc/nginx/sites-enabled/default; then sudo rm -f /etc/nginx/sites-enabled/default; fi
sudo systemctl enable --now nginx
sudo nginx -t && sudo systemctl reload nginx
```

The `default` (certbot rules from step 4) intercepts `<domain>` and returns 404 — remove it so LIME responds.
