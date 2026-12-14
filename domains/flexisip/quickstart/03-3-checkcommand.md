Шаг 3: checkCommand (installer)

```bash
redis-cli ping 2>/dev/null | grep -q PONG
```

Exit code 0 — Redis отвечает, шаг можно пропустить.
