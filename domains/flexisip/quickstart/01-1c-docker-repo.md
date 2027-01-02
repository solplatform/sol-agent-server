Step 1.1c: Docker — APT Repository (Debian 11, bullseye)

```bash
sudo tee /etc/apt/sources.list.d/docker.list >/dev/null <<'DEOF'
deb [arch=amd64 signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/debian bullseye stable
DEOF
sudo apt update
```

`bullseye` — for Debian 11; for another release, get the codename from `/etc/os-release` (`VERSION_CODENAME`).
