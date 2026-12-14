Шаг 1: checkCommand (installer)

```bash
command -v docker >/dev/null 2>&1 && docker --version
```

Exit code 0 — Docker установлен (любым способом: `docker-ce`, `docker.io` или из исходников), шаг можно пропустить.
