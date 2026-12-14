Шаг 4: Проверка

```bash
sudo docker logs xmobile-flexisip 2>&1 | tail -n 50
# ожидать старт Agent / Listening, без fatal SOCI
```

Exit code 0 — Flexisip работает (контейнер `xmobile-flexisip` или systemd-сервис), шаг можно пропустить.
