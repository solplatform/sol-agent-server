Шаг 4: TLS-сертификат (Certbot + Nginx)

Запросите у пользователя identity-домен (например `sip.example.com`). Домен должен иметь A-запись на IP сервера.

```bash
# Установка Nginx + Certbot
sudo apt-get install -y nginx certbot python3-certbot-nginx

# Получение сертификата Let's Encrypt
sudo certbot --nginx -d <domain>

# Сертификат сохранён в:
# /etc/letsencrypt/live/<domain>/fullchain.pem  (cert)
# /etc/letsencrypt/live/<domain>/privkey.pem   (key)
```

Подставьте пути в `flexisip.conf` [global]:
```ini
tls-certificates-file=/etc/letsencrypt/live/<domain>/fullchain.pem
tls-certificates-private-key=/etc/letsencrypt/live/<domain>/privkey.pem
tls-required=true
```

Transports: `--transports=sips:<domain>` для TLS на 5061.
Подробнее — §19 installation.md.
