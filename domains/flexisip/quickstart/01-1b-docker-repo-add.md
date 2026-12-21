Шаг 1: Docker (репозиторий, добавление)

```bash
. /etc/os-release
DISTRO=${ID:-ubuntu}
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/${DISTRO} ${VERSION_CODENAME} stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt update
```

> **Примечание:** `Unable to locate package` у `docker-compose-plugin` — репозиторий не подключён.
