Шаг 1: checkCommand (installer)

```bash
command -v docker && docker compose version && command -v go && command -v php && command -v mysql && command -v redis-cli && /usr/sbin/nginx -v
```

Exit code 0 только если установлены ВСЕ компоненты шага 1 (Docker + compose, Go, PHP, MySQL клиент, redis-cli, nginx) — иначе шаг запускается заново. `nginx` — по полному пути `/usr/sbin/nginx` (в non-root SSH PATH без `/usr/sbin`).
