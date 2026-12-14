# Шаг 1: Подготовка сервера

Установка базовых пакетов: Docker, MySQL, Nginx, PHP-FPM, Go, Redis, Git.

## Docker

Пакет `docker-compose-plugin` отсутствует в стандартных репозиториях Ubuntu. Сначала добавьте официальный Docker-репозиторий:

```bash
sudo apt update
sudo apt install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt update
```

> **Примечание:** Если `apt install docker-compose-plugin` выдаёт `Unable to locate package`, значит Docker-репозиторий не подключён — выполните шаги выше.

Теперь устанавливайте всё остальное:

```bash
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin mysql-server nginx php-fpm \
  python3-pip git curl redis-tools
sudo systemctl enable --now docker
```

## Go

Go нужен для сборки xmobile-admin (версия ≥ указанной в `go.mod` репозитория).

## Проверка

```bash
sudo docker run hello-world
docker compose version
docker --version
mysql --version
nginx -v
```

## checkCommand (installer)

```bash
dpkg -s docker-ce
```

Exit code 0 — Docker установлен, шаг можно пропустить.
