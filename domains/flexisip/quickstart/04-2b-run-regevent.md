Step 4: Regevent Server (SUBSCRIBE reg)

```bash
sudo docker rm -f xmobile-flexisip-regevent 2>/dev/null || true
sudo docker run -d --name xmobile-flexisip-regevent --restart unless-stopped --network host \
  -v /etc/flexisip/flexisip.conf:/usr/local/etc/flexisip/flexisip.conf:ro \
  etnperlong/flexisip:latest --server regevent -c /usr/local/etc/flexisip/flexisip.conf
```

Listens on `:6065`; the proxy connects to it via `regevent-server=sip:127.0.0.1:6065;transport=tcp`.
