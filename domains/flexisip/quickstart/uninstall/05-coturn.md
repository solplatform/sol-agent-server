Step 5: Uninstall — Coturn

```bash
sudo systemctl disable --now coturn 2>/dev/null || true
sudo apt-get purge -y coturn 2>/dev/null || true
sudo rm -f /etc/turnserver.conf /etc/turnserver.conf.bak
```
