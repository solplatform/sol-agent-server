Шаг 1.1a: Docker — очистка, зависимости, ключ (Debian 11)

```bash
# 1. Очистка старых Docker-репозиториев и ключей
sudo rm -f /etc/apt/sources.list.d/docker* /etc/apt/keyrings/docker*
# 2. Зависимости + права keyrings (chown root:root лечит ключ 0 байт)
sudo apt update
sudo apt install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo chown root:root /etc/apt/keyrings
# 3. Ключ Docker (curl -o, не pipe)
sudo curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
```
