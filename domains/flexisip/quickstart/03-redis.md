# Шаг 3: Redis (Registrar)

Installation step 3 of 8 for Flexisip exchange node: Redis registrar. This is step 3 of 8. Installation plan step by step.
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
redis-cli ping 2>/dev/null | grep -q PONG
```

Exit code 0 — Redis отвечает, шаг можно пропустить.

> **Примечание:** Если Redis уже установлен (системный пакет или контейнер) — не запускайте новый контейнер; проверьте, что он слушает `6379` и доступен:
> ```bash
> redis-cli -h 127.0.0.1 -p 6379 ping
> ```
