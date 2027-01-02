Step 4: TLS certificate (Certbot + Nginx)

Domain with A record to IP required. Android 11/SolSIP: RSA + ISRG Root X1 chain.

```bash
sudo apt-get install -y nginx certbot python3-certbot-nginx
sudo certbot --nginx -d <domain> --non-interactive --agree-tos \
  --register-unsafely-without-email --key-type rsa --preferred-chain 'ISRG Root X1'
sudo mkdir -p /etc/flexisip/tls
sudo cp /etc/letsencrypt/live/<domain>/fullchain.pem /etc/flexisip/tls/
sudo cp /etc/letsencrypt/live/<domain>/privkey.pem /etc/flexisip/tls/
```
Verify: `openssl s_client -connect <domain>:5061` → issuer `ISRG Root X1`.
