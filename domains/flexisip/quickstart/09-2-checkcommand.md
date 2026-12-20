Шаг 9: checkCommand (installer)

```bash
ss -tln|grep -q :6064&&cd /var/www/xmobile-lime&&grep -q lime_catalog_ lime.php&&grep -q lime_catalog_ authenticated_lime.php&&[ "$(sudo docker exec xmobile-redis redis-cli HLEN fs:conference-focus@<domain>)" = 1 ]&&curl -sk -X POST -H 'From: <sip:a@<domain>>' -w %{http_code} https://<domain>/lime-server/lime-server.php|grep -q 401
```

Exit code 0 — conference слушает `:6064` (focus в Redis, HLEN=1), LIME xmobile-lime (hooks в обоих PHP) отвечает `401`; шаг пропускается. Иначе скрипты доустановят conference и LIME.
