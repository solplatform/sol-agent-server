Step 1: Uninstall — directories (after package purge)

```bash
sudo rm -rf /var/lib/docker /var/lib/containerd /var/lib/mysql \
  /etc/apt/sources.list.d/docker.list /etc/apt/keyrings/docker.asc \
  /usr/local/go /usr/bin/go
```

Order matters: first purge packages (`01-prepare.md`), then delete directories — otherwise `mariadb-server` remains without datadir (service active, `CREATE DATABASE` → errno 2).
