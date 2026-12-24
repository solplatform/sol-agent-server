Шаг 1: Docker (репозиторий)

Пакет `docker-compose-plugin` отсутствует в стандартных репозиториях Ubuntu/Debian. Сначала добавьте официальный Docker-репозиторий:

```bash
. /etc/os-release
DISTRO=${ID:-ubuntu}
sudo apt update
sudo apt install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
# Docker URL always uses lowercase 'debian' — not ${DISTRO} which may be 'Debian'
curl -fsSL https://download.docker.com/linux/debian/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
```
