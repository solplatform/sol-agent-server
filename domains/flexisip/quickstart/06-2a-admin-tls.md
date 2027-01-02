Step 6: TLS for xmobile-admin

```bash
sudo chgrp xmobile /etc/flexisip/tls/privkey.pem
sudo chmod 640 /etc/flexisip/tls/privkey.pem
sudo chmod 644 /etc/flexisip/tls/fullchain.pem
```

xmobile-admin runs under user `xmobile` and uses the same Certbot certificates as Flexisip; SolSIP opens `https://{domain}:8092`.
