Шаг 4: TLS-сертификат (Certbot + Nginx)

Нужен identity-домен с A-записью на IP сервера.

```bash
sudo apt-get install -y nginx certbot python3-certbot-nginx
sudo certbot --nginx -d <domain> --non-interactive --agree-tos --register-unsafely-without-email
sudo mkdir -p /etc/flexisip/tls
sudo cp /etc/letsencrypt/live/<domain>/fullchain.pem /etc/flexisip/tls/
sudo cp /etc/letsencrypt/live/<domain>/privkey.pem /etc/flexisip/tls/
```
