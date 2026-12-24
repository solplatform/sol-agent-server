Шаг 1: Docker (репозиторий)

Пакет `docker-compose-plugin` отсутствует в стандартных репозиториях большинства дистрибутивов. Сначала определите ОС и установите зависимости:

```bash
# Diagnose OS and package manager
. /etc/os-release
echo "OS: $ID $VERSION_ID ($VERSION_CODENAME)"
which apt dnf zypper yum 2>/dev/null | head -1
# Install prerequisites (auto-detect package manager)
if command -v apt &>/dev/null; then
    sudo apt update && sudo apt install -y ca-certificates curl gnupg
elif command -v dnf &>/dev/null; then
    sudo dnf install -y ca-certificates curl gnupg
elif command -v yum &>/dev/null; then
    sudo yum install -y ca-certificates curl gnupg
elif command -v zypper &>/dev/null; then
    sudo zypper install -y ca-certificates curl gnupg
fi
# Create keyrings directory
sudo install -m 0755 -d /etc/apt/keyrings 2>/dev/null || sudo mkdir -p /etc/pki/rpm-gpg
```
