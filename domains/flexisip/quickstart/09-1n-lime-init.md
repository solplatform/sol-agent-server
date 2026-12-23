Шаг 9: LIME — таблицы, php-fpm, smoke 401

```bash
cd /var/www/xmobile-lime && sudo -u www-data php lime-createBase.php --config_path /etc/xmobile-lime/lime-server.conf --curve C25519 || true
for s in php8.5-fpm php8.4-fpm php8.3-fpm php-fpm; do sudo systemctl is-active -q $s && sudo systemctl restart $s && break || true; done
curl -sk -X POST -H 'From: <sip:probe@<domain>>' -o /dev/null -w '%{http_code}\n' https://<domain>/lime-server/lime-server.php
```

Ожидается `401` (Digest).
