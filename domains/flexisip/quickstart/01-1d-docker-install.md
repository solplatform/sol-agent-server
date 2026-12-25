Шаг 1.1d: Docker — установка пакетов

```bash
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin nginx php-fpm python3-pip git curl unzip redis-tools
sudo apt install -y mysql-server || sudo apt install -y default-mysql-server
sudo systemctl enable --now docker
```

Пакет `docker-ce` идёт с плагинами; `mysql-server` на Debian 11 может отсутствовать — тогда ставится `default-mysql-server` (MariaDB).
