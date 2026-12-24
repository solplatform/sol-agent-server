Шаг 1.1: Docker (Debian 11)

Цель: Docker CE + плагины, nginx, mysql, php-fpm, redis.

```bash
# 1. Очистка старых репозиториев и ключей
sudo rm -f /etc/apt/sources.list.d/docker* /etc/apt/keyrings/docker*

# 2. Зависимости + права keyrings (chown root:root решает проблему 0 байт!)
sudo apt update
sudo apt install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo chown root:root /etc/apt/keyrings

# 3. Ключ Docker (curl -o, не pipe!)
sudo curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc

# 4. Репозиторий (Debian docker.list, не CentOS docker-ce.list!)
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/debian $(. /etc/os-release && echo $VERSION_CODENAME) stable" | sudo tee /etc/apt/sources.list.d/docker.list >/dev/null
sudo apt update

# 5. Установка
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin nginx php-fpm python3-pip git curl unzip redis-tools
sudo apt install -y mysql-server || sudo apt install -y default-mysql-server
sudo systemctl enable --now docker

# 6. Проверка
docker --version && docker compose version && nginx -v && mysql --version
```
