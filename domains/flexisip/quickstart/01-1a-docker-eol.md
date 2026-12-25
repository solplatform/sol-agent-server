Шаг 1.1a: Docker — подготовка, Debian 11 EOL (security → archive)

```bash
# 1. Очистка старых Docker-репозиториев и ключей
sudo rm -f /etc/apt/sources.list.d/docker* /etc/apt/keyrings/docker*
# 2. Debian 11 (bullseye) EOL: security.debian.org отдаёт 404 на пул пакетов —
#    переключаем security-строки на archive.debian.org
sudo sed -i -E 's#https?://security\.debian\.org(/debian-security)?/?#https://archive.debian.org/debian-security/#g' \
  /etc/apt/sources.list /etc/apt/sources.list.d/*.list 2>/dev/null || true
sudo apt update
```
