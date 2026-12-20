Шаг 4: Удаление — Flexisip proxy и конфиг

```bash
sudo docker rm -f xmobile-flexisip xmobile-flexisip-regevent 2>/dev/null || true
sudo rm -rf /etc/flexisip 2>/dev/null || true
```
