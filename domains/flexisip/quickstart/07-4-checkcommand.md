Шаг 7: checkCommand (installer)

```bash
test -s /dev/shm/firebase-service-account.json && sudo docker inspect -f '{{.State.Status}}' xmobile-flexisip 2>/dev/null | grep -qx running
```

Exit code 0 — ключ на месте и контейнер Flexisip работает (не restarting), шаг можно пропустить.
