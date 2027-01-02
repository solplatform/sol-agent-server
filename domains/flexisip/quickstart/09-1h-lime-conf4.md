Step 9: LIME — config (4/4): permissions and symlink

```bash
sudo chmod 640 /etc/xmobile-lime/lime-server.conf && sudo chown root:www-data /etc/xmobile-lime/lime-server.conf
sudo mkdir -p /etc/lime-server && sudo ln -sfn /etc/xmobile-lime/lime-server.conf /etc/lime-server/lime-server.conf
```
