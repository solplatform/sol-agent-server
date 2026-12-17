Шаг 5: Проверка

```bash
ss -ulnp | grep 3478
```

Exit code 0 — Coturn активен (systemd-сервис или процесс `turnserver`), шаг можно пропустить.
