Step 1: Uninstall — stop services and packages

```bash
sudo systemctl disable --now docker docker.socket mariadb mysql nginx 2>/dev/null || true
for p in docker-ce docker-ce-cli containerd.io docker-buildx-plugin \
  docker-compose-plugin docker.io docker-compose \
  default-mysql-server mariadb-server mariadb-client \
  nginx nginx-core nginx-common php-fpm php7.4-fpm php7.4-cli php7.4-common \
  redis-tools python3-pip; do
  sudo apt-get purge -y "$p" 2>/dev/null || true
done
sudo apt-get autoremove -y
```
