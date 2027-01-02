Step 1: checkCommand (installer)

```bash
command -v docker && docker compose version && command -v go && command -v php && command -v mysql && command -v redis-cli && test -x /usr/sbin/nginx
```

Exit code 0 only if ALL Step 1 components are installed (Docker + compose, Go, PHP, MySQL client, redis-cli, nginx) — otherwise the step runs again. `nginx` — by full path `/usr/sbin/nginx` (in non-root SSH, PATH does not include `/usr/sbin`).
