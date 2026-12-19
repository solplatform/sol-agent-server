Шаг 5: checkCommand (installer)

```bash
pgrep -x turnserver >/dev/null && sudo grep -q 'solagent-mode: <server-mode>' /etc/turnserver.conf
```

Exit code 0 — Coturn активен и `/etc/turnserver.conf` настроен под выбранный режим (`vps`/`nat`); шаг можно пропустить. При смене режима проверка не пройдёт — конфиг TURN перезапишется и Coturn перезапустится.
