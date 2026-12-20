Шаг 1: Удаление — Docker и базовые пакеты

```bash
sudo systemctl disable --now docker docker.socket 2>/dev/null || true
for p in docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin docker.io docker-compose mysql-server nginx php-fpm python3-pip redis-tools; do sudo apt-get purge -y "$p" 2>/dev/null || true; done
sudo apt-get autoremove -y
sudo rm -rf /var/lib/docker /var/lib/containerd /var/lib/mysql /etc/apt/sources.list.d/docker.list /etc/apt/keyrings/docker.asc /usr/local/go /usr/bin/go
```
