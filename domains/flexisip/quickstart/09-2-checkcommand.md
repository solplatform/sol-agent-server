Step 9: checkCommand (installer)

```bash
ss -tln|grep -q :6064&&cd /var/www/xmobile-lime&&grep -q lime_catalog_ lime.php&&grep -q lime_catalog_ authenticated_lime.php&&[ "$(sudo docker exec xmobile-redis redis-cli HLEN fs:conference-focus@<domain>)" = 1 ]&&curl -sk -X POST -H 'From: <sip:a@<domain>>' -w %{http_code} https://<domain>/lime-server/lime-server.php|grep -q 401
```

Exit code 0 — conference is listening on `:6064` (focus in Redis, HLEN=1), LIME (hooks in both PHP files) returns `401`; step is skipped. Otherwise substeps 09-1… will install conference and LIME.
