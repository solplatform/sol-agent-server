Шаг 3: Проверка

```bash
redis-cli ping
# → PONG
ss -tlnp | grep 6379
# → 127.0.0.1:6379 (НЕ 0.0.0.0)
sudo docker inspect -f '{{.HostConfig.Binds}}' xmobile-redis
# → ... xmobile-redis-data:/data
```

Exit code 0 — Redis отвечает, шаг можно пропустить.

> Системный redis тоже ок, если слушает только `127.0.0.1:6379` и с персистентностью (AOF). Без неё рестарт Redis теряет регистрации и `fs:conference-focus@<domain>` (группы → 404).
