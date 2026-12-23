Шаг 9: LIME — конфиг (4/4): права и symlink

```bash
sudo chmod 640 /etc/xmobile-lime/lime-server.conf && sudo chown root:www-data /etc/xmobile-lime/lime-server.conf
sudo mkdir -p /etc/lime-server && sudo ln -sfn /etc/xmobile-lime/lime-server.conf /etc/lime-server/lime-server.conf
```
