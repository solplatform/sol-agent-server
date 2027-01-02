Step 9: LIME — CA and permissions

```bash
sudo cp /etc/ssl/certs/ca-certificates.crt /etc/xmobile-lime/cafile.pem
sudo curl -fsSL -o /tmp/rootca.pem https://PLACEHOLDER_SCRIPT_DOWNLOAD_URL/flexisip/xmobile-catalog-root-ca.pem && sudo cat /tmp/rootca.pem >> /etc/xmobile-lime/cafile.pem
sudo chmod 644 /etc/xmobile-lime/cafile.pem
sudo chown -R www-data:www-data /var/www/xmobile-lime /var/opt/belledonne-communications/log/lime-server /var/log/xmobile-lime
```
