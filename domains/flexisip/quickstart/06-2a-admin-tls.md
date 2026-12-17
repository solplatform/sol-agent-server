Шаг 6: TLS для xmobile-admin

```bash
sudo chgrp xmobile /etc/flexisip/tls/privkey.pem
sudo chmod 640 /etc/flexisip/tls/privkey.pem
sudo chmod 644 /etc/flexisip/tls/fullchain.pem
```

xmobile-admin работает под user `xmobile` и использует те же сертификаты Certbot, что Flexisip; SolSIP открывает `https://{domain}:8092`.