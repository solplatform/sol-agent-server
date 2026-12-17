Шаг 4: checkCommand (installer)

```bash
sudo docker inspect -f '{{.State.Status}}' xmobile-flexisip 2>/dev/null | grep -qx running
```

Exit code 0 — контейнер `xmobile-flexisip` именно `running` (не restarting), шаг можно пропустить.
