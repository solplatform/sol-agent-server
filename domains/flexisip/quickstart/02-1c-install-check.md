Step 2: MySQL / MariaDB Installation (verification)

```bash
systemctl is-active mysql 2>/dev/null || systemctl is-active mariadb 2>/dev/null
```

Exit code 0 — service is active, database is ready for configuration.
