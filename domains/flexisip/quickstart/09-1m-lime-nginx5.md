Шаг 9: LIME — nginx vhost (5/5): включить

```bash
sudo ln -sfn /etc/nginx/sites-available/lime-<domain>.conf /etc/nginx/sites-enabled/lime-<domain>.conf
sudo systemctl enable --now nginx
sudo nginx -t && sudo systemctl reload nginx
```
