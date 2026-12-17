Шаг 4: TLS-сертификат (Certbot + Nginx)

Нужен домен с A-записью на IP. Android 11/SolSIP: RSA + цепочка ISRG Root X1.

```bash
sudo apt-get install -y nginx certbot python3-certbot-nginx
sudo certbot --nginx -d <domain> --non-interactive --agree-tos \
  --register-unsafely-without-email --key-type rsa --preferred-chain 'ISRG Root X1'
sudo mkdir -p /etc/flexisip/tls
sudo cp /etc/letsencrypt/live/<domain>/fullchain.pem /etc/flexisip/tls/
sudo cp /etc/letsencrypt/live/<domain>/privkey.pem /etc/flexisip/tls/
```
Проверка: `openssl s_client -connect <domain>:5061` → issuer `ISRG Root X1`.
