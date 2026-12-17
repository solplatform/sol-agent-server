Шаг 4: TLS-сертификат (Certbot + Nginx)

Нужен identity-домен (например `sip.example.com`) с A-записью на IP сервера.

```bash
sudo apt-get install -y nginx certbot python3-certbot-nginx
sudo certbot --nginx -d <domain>
# Копируем сертификаты в каталог, монтируемый в контейнер Flexisip
sudo mkdir -p /etc/flexisip/tls
sudo cp /etc/letsencrypt/live/<domain>/fullchain.pem /etc/flexisip/tls/
sudo cp /etc/letsencrypt/live/<domain>/privkey.pem /etc/flexisip/tls/
```
Подробнее — §19 installation.md.
