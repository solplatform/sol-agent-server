Step 3: Verification

```bash
redis-cli ping
# → PONG
ss -tlnp | grep 6379
# → 127.0.0.1:6379 (NOT 0.0.0.0)
sudo docker inspect -f '{{.HostConfig.Binds}}' xmobile-redis
# → ... xmobile-redis-data:/data
```

Exit code 0 — Redis responds, step can be skipped.

> System Redis is also fine if it listens only on `127.0.0.1:6379` and with persistence (AOF). Without it, a Redis restart loses registrations and `fs:conference-focus@<domain>` (groups → 404).
