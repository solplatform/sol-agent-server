Шаг 8: Удаление — firewall

```bash
sudo ufw --force disable 2>/dev/null || true
sudo ufw --force reset 2>/dev/null || true
sudo rm -f /etc/xmobile/.net_configured
```
