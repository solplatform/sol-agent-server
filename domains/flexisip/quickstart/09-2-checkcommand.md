Шаг 9: checkCommand (installer)

```bash
ss -tln|grep -q :6064&&curl -sk -X POST -H 'From: <sip:a@<domain>>' -w %{http_code} https://<domain>/lime-server/lime-server.php|grep -q 401
```

Exit code 0 — conference слушает `127.0.0.1:6064` и LIME отвечает `401 Digest`; шаг пропускается. Иначе скрипты доустановят conference и LIME.
