Шаг 1: Удаление — каталоги (после purge пакетов)

```bash
sudo rm -rf /var/lib/docker /var/lib/containerd /var/lib/mysql \
  /etc/apt/sources.list.d/docker.list /etc/apt/keyrings/docker.asc \
  /usr/local/go /usr/bin/go
```

Порядок важен: сначала purge пакетов (`01-prepare.md`), потом удаление каталогов — иначе остаётся `mariadb-server` без datadir (сервис active, `CREATE DATABASE` → errno 2).
