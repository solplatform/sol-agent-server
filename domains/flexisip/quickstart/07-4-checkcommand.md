Step 7: checkCommand (installer)

```bash
test -s /dev/shm/firebase-service-account.json && sudo docker top xmobile-flexisip >/dev/null && sudo grep -q firebase-service /etc/flexisip/flexisip.conf
```

Exit code 0 — the key is in place and the Flexisip container is running (not restarting), this step can be skipped.
