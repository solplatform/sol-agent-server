# Шаг 3: Redis (Registrar)

Запуск Redis как registrar для Flexisip.

## Запуск контейнера

```bash
sudo docker run -d --name xmobile-redis --restart unless-stopped \
  -p 6379:6379 redis:7
```

## Проверка

```bash
redis-cli ping
# → PONG
```

## checkCommand (installer)

```bash
redis-cli ping | grep PONG
```

Exit code 0 — Redis отвечает, шаг можно пропустить.
