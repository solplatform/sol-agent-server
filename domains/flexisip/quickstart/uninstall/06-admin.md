Step 6: Uninstall — xmobile-admin

```bash
sudo systemctl disable --now xmobile-admin 2>/dev/null || true
sudo rm -f /etc/systemd/system/xmobile-admin.service /etc/xmobile/xmobile-admin.env
sudo systemctl daemon-reload
sudo rm -rf /opt/xmobile/admin
sudo userdel xmobile 2>/dev/null || true
sudo mysql -e "DELETE FROM xmobile_sip.accounts WHERE login='admin' AND domain='<domain>';" 2>/dev/null || true
```
