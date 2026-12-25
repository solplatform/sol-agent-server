Шаг 1.1b: Docker — зависимости и GPG-ключ

```bash
sudo apt install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo chown root:root /etc/apt/keyrings
# Ключ Docker (curl -o, не pipe; chown root:root лечит ключ 0 байт)
sudo curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
```
