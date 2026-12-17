Шаг 1: Docker (установка)

Теперь устанавливайте всё остальное:

```bash
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin mysql-server nginx php-fpm \
  python3-pip git curl unzip redis-tools
sudo systemctl enable --now docker
```
