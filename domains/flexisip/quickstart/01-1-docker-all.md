Шаг 1.1: Docker (репозиторий и установка)

Цель: установить Docker CE + плагины, nginx, mysql, php-fpm, redis.

```bash
# 1. Очистка старых репозиториев и ключей
sudo rm -f /etc/apt/sources.list.d/docker*.list
sudo rm -f /etc/apt/keyrings/docker*.gpg /etc/apt/keyrings/docker*.asc

# 2. Установка зависимостей
sudo apt update
sudo apt install -y ca-certificates curl gnupg

# 3. Скачивание ключа Docker (в tmp, потом копируем с sudo)
curl -fsSL https://download.docker.com/linux/debian/gpg -o /tmp/docker.gpg
sudo install -m 0755 -d /etc/apt/keyrings
sudo mv /tmp/docker.gpg /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc

# 4. Добавление репозитория (всегда debian, не ID!)
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/debian $(lsb_release -cs 2>/dev/null || echo bullseye) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt update

# 5. Установка пакетов
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin nginx php-fpm python3-pip git curl unzip redis-tools
sudo apt install -y mysql-server || sudo apt install -y default-mysql-server
sudo systemctl enable --now docker

# 6. Проверка
docker --version && docker compose version && nginx -v && mysql --version
```
