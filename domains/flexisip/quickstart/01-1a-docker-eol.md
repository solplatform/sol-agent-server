Step 1.1a: Docker — Preparation, Debian 11 EOL (security → archive)

```bash
# 1. Clean up old Docker repositories and keys
sudo rm -f /etc/apt/sources.list.d/docker* /etc/apt/keyrings/docker*
# 2. Debian 11 (bullseye) EOL: security.debian.org returns 404 for the package pool —
#    switch security lines to archive.debian.org
sudo sed -i -E 's#https?://security\.debian\.org(/debian-security)?/?#https://archive.debian.org/debian-security/#g' \
  /etc/apt/sources.list /etc/apt/sources.list.d/*.list 2>/dev/null || true
sudo apt update
```
