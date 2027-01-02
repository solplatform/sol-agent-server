Step 5: checkCommand (installer)

```bash
pgrep -x turnserver&&sudo grep -q 'solagent-mode: <server-mode>' /etc/turnserver.conf
```

Exit code 0 — Coturn is active and `/etc/turnserver.conf` is configured for the selected mode (`vps`/`nat`); step can be skipped. Changing the mode will cause the check to fail — the TURN config will be overwritten and Coturn will be restarted.
