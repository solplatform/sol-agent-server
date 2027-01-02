Step 1.1d: Docker — Package Installation

```bash
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin nginx php-fpm python3-pip git curl unzip redis-tools
sudo apt install -y mysql-server || sudo apt install -y default-mysql-server
sudo systemctl enable --now docker
```

The `docker-ce` package comes with plugins; `mysql-server` may be unavailable on Debian 11 — in that case, `default-mysql-server` (MariaDB) is installed.
