Шаг 1.1b: Docker — APT-репозиторий (Debian 11, bullseye)

```bash
sudo tee /etc/apt/sources.list.d/docker.list >/dev/null <<'DEOF'
deb [arch=amd64 signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/debian bullseye stable
DEOF
sudo apt update
```

`bullseye` — для Debian 11; для другого выпуска взять codename из `/etc/os-release` (`VERSION_CODENAME`).
