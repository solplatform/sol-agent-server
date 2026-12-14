Шаг 1: Docker (репозиторий, добавление)

```bash
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt update
```

> **Примечание:** Если `apt install docker-compose-plugin` выдаёт `Unable to locate package`, значит Docker-репозиторий не подключён — выполните шаги выше.
