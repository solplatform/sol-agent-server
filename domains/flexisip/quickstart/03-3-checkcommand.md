Шаг 3: checkCommand (installer)

```bash
redis-cli ping 2>/dev/null | grep -q PONG && redis-cli info persistence 2>/dev/null | grep -q 'aof_enabled:1'
```

Exit code 0 — Redis отвечает и включён AOF (регистрации переживают рестарт); шаг пропускается. Без AOF шаг выполнится заново: миграция существующего Redis — `installation.md` §6.2.
