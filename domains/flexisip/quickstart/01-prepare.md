# Step 1: Server Preparation

Base packages: Docker, MySQL, Nginx, PHP-FPM, Go, Redis, Git.

## Diagnostics (before installation)

```bash
cat /etc/os-release | head -5
test -w /etc/apt/keyrings && echo writable || echo NOT_WRITABLE
curl -fsS -o /dev/null -w "%{http_code}" https://download.docker.com/linux/debian/gpg; echo
```

## Sections

[01-1a](01-1a-docker-eol.md) · [01-1b](01-1b-docker-key.md) · [01-1c](01-1c-docker-repo.md) · [01-1d](01-1d-docker-install.md) · [01-2](01-2-go.md) · [01-3](01-3-check.md) · [01-4](01-4-checkcommand.md)
