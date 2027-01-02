Step 3: checkCommand (installer)

```bash
redis-cli ping 2>/dev/null | grep -q PONG && redis-cli info persistence 2>/dev/null | grep -q 'aof_enabled:1'
```

Exit code 0 — Redis responds and AOF is enabled (registrations survive restart); step is skipped. Without AOF, the step runs again: migration of existing Redis — `installation.md` §6.2.
