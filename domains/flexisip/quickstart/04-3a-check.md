Шаг 4: Проверка

```bash
sudo docker logs xmobile-flexisip 2>&1 | tail -n 50
# ожидать старт Agent / Listening, без fatal SOCI
```

Лог для проверки; статус шага подтверждает `checkCommand` (контейнер `running`).
