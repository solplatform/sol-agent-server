Шаг 9: checkCommand (installer)

```bash
ss -tln|grep -q :6064&&cd /var/www/xmobile-lime&&grep -q lime_catalog_ lime.php&&grep -q lime_catalog_ authenticated_lime.php&&curl -sk -X POST -H 'From: <sip:a@<domain>>' -w %{http_code} https://<domain>/lime-server/lime-server.php|grep -q 401
```

Exit code 0 — conference слушает `127.0.0.1:6064`, LIME из репозитория xmobile-lime (catalog hooks в обоих PHP) отвечает `401 Digest`; шаг пропускается. Иначе скрипты доустановят conference и LIME.
