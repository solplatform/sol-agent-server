Шаг 8: Проверка портов

```bash
ss -tlnp | grep -E '5060|5061|8092|6065' || true
ss -tlnp | grep 6379   # должно быть 127.0.0.1:6379, НЕ 0.0.0.0
ss -ulnp | grep -E '3478|5060' || true
sudo docker ps --format '{{.Names}} {{.Status}}' | grep -E 'flexisip|redis' || true
sudo ufw status numbered
```

Порты должны слушать локально и быть открыты в security group провайдера. `6379` (redis) и `3306` (mysql) наружу НЕ открывать: redis без пароля → RCE/майнер.
