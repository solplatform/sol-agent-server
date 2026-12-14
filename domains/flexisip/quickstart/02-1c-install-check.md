Шаг 2: Установка MySQL / MariaDB (проверка)

```bash
systemctl is-active mysql 2>/dev/null || systemctl is-active mariadb 2>/dev/null
```

Exit code 0 — сервис активен, база готова к настройке.
