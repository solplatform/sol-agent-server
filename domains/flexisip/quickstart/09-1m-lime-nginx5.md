Шаг 9: LIME — nginx vhost (5/5): включить

```bash
sudo ln -sfn /etc/nginx/sites-available/lime-<domain>.conf /etc/nginx/sites-enabled/lime-<domain>.conf
if sudo grep -qs '<domain>' /etc/nginx/sites-enabled/default; then sudo rm -f /etc/nginx/sites-enabled/default; fi
sudo systemctl enable --now nginx
sudo nginx -t && sudo systemctl reload nginx
```

`default` (его правил certbot на шаге 4) перехватывает `<domain>` и отдаёт 404 — удаляем, чтобы отвечал LIME.
