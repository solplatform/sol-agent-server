Шаг 5: Проверка

```bash
ss -ulnp | grep 3478
# в каталоге домена: turn_enabled=true
```

Exit code 0 — Coturn активен (systemd-сервис или процесс `turnserver`), шаг можно пропустить.
