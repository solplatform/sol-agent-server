Step 5: Check

```bash
ss -ulnp | grep 3478
```

Exit code 0 — Coturn is active (systemd service or `turnserver` process), step can be skipped.
