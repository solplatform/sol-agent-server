Шаг 2: Инициализация datadir (если удалён/пуст)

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

Если `/var/lib/mysql` пропал (uninstall): сервис active, только `information_schema`, `CREATE DATABASE` → errno 2.
