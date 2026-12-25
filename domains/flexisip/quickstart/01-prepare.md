# Шаг 1: Подготовка сервера

Базовые пакеты: Docker, MySQL, Nginx, PHP-FPM, Go, Redis, Git.

## Диагностика (перед установкой)

```bash
cat /etc/os-release | head -5
test -w /etc/apt/keyrings && echo writable || echo NOT_WRITABLE
ls -la /etc/apt/sources.list.d/docker* 2>/dev/null || echo no docker repo
curl -fsS -o /dev/null -w "%{http_code}" https://download.docker.com/linux/debian/gpg; echo
```

## Разделы

[01-1a](01-1a-docker-key.md) · [01-1b](01-1b-docker-repo.md) · [01-1c](01-1c-docker-install.md) · [01-2](01-2-go.md) · [01-3](01-3-check.md) · [01-4](01-4-checkcommand.md)
