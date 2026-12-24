# Шаг 1: Подготовка сервера

Установка базовых пакетов: Docker, MySQL, Nginx, PHP-FPM, Go, Redis, Git.

## Диагностика окружения (выполни перед установкой)

```bash
# 1. Информация об ОС
cat /etc/os-release | head -5
# 2. Package manager
which apt dnf yum zypper 2>/dev/null | head -1
# 3. Сеть (проверка внешних URL)
curl -fsSL -o /dev/null -w "%{http_code}" https://download.docker.com/linux/debian/gpg
echo ""
# 4. Существующие Docker-репозитории
ls -la /etc/apt/sources.list.d/docker* 2>/dev/null || echo "no docker repo"
# 5. Существующие Docker-ключи
ls -la /etc/apt/keyrings/docker* 2>/dev/null || echo "no docker keys"
# 6. Yandex-зеркала (если есть — они могут блокировать внешние URL)
grep -r yandex /etc/apt/sources.list /etc/apt/sources.list.d/ 2>/dev/null || echo "no yandex mirrors"
```

## Разделы

- [01-1: Docker (репозиторий и установка)](01-1-docker-all.md)
- [01-2: Go](01-2-go.md)
- [01-3: Проверка](01-3-check.md)
- [01-4: checkCommand](01-4-checkcommand.md)
