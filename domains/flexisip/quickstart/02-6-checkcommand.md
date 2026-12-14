Шаг 2: checkCommand (installer)

```bash
systemctl is-active --quiet mysql 2>/dev/null || systemctl is-active --quiet mariadb 2>/dev/null
```

Exit code 0 — MySQL/MariaDB активен, шаг можно пропустить.
