Шаг 4: checkCommand (installer)

```bash
docker ps --format '{{.Names}}' 2>/dev/null | grep -q xmobile-flexisip || systemctl is-active --quiet flexisip
```

Exit code 0 — Flexisip работает (контейнер `xmobile-flexisip` или systemd-сервис), шаг можно пропустить.
