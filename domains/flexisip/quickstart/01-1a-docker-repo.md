Шаг 1: Docker (репозиторий)

Пакет `docker-compose-plugin` отсутствует в стандартных репозиториях Ubuntu. Сначала добавьте официальный Docker-репозиторий:

```bash
sudo apt update
sudo apt install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
```
