Step 2: Initialize datadir (if deleted/empty)

```bash
sudo test -d /var/lib/mysql/mysql || {
  sudo systemctl stop mysql mariadb 2>/dev/null || true
  sudo mkdir -p /var/lib/mysql && sudo chown mysql:mysql /var/lib/mysql
  if command -v mariadb-install-db >/dev/null 2>&1; then
    sudo mariadb-install-db --user=mysql
  else
    sudo mysqld --initialize-insecure --user=mysql
  fi
  sudo systemctl start mysql 2>/dev/null || sudo systemctl start mariadb
}
```

If `/var/lib/mysql` is missing (after uninstall): service is active, only `information_schema` exists, `CREATE DATABASE` → errno 2.
