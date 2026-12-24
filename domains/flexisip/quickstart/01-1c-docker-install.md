Шаг 1: Docker (установка)

```bash
# Auto-detect package manager and install
if command -v apt &>/dev/null; then
    sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin nginx php-fpm \
      python3-pip git curl unzip redis-tools
    sudo apt install -y mysql-server || sudo apt install -y default-mysql-server
elif command -v dnf &>/dev/null; then
    sudo dnf install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin nginx php-fpm \
      python3-pip git curl unzip redis-tools
    sudo dnf install -y mysql-server
elif command -v yum &>/dev/null; then
    sudo yum install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin nginx php-fpm \
      python3-pip git curl unzip redis-tools
    sudo yum install -y mysql-server
fi
sudo systemctl enable --now docker
```
