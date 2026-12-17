Шаг 7: checkCommand (installer)

```bash
test -s /dev/shm/firebase-service-account.json && sudo docker top xmobile-flexisip >/dev/null && sudo grep -q firebase-service /etc/flexisip/flexisip.conf
```

Exit code 0 — ключ на месте и контейнер Flexisip работает (не restarting), шаг можно пропустить.
