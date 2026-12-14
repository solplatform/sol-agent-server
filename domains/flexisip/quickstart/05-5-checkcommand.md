Шаг 5: checkCommand (installer)

```bash
systemctl is-active --quiet coturn 2>/dev/null || pgrep -x turnserver >/dev/null
```

Exit code 0 — Coturn активен (systemd-сервис или процесс `turnserver`), шаг можно пропустить.
