Шаг 1: Docker (репозиторий, добавление)

```bash
. /etc/os-release
DISTRO=${ID:-ubuntu}
# Remove ALL existing Docker repo files (Debian may have docker.list AND docker-listing.list)
sudo rm -f /etc/apt/sources.list.d/docker*.list
# Remove empty/wrong key
sudo rm -f /etc/apt/keyrings/docker.asc
# Download Docker GPG key
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/debian/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
# Add Docker repo (lowercase 'debian' — Debian uses lowercase in URL)
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/${DISTRO} ${VERSION_CODENAME} stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt update
```

> **Примечание:** `Unable to locate package` у `docker-compose-plugin` — репозиторий не подключён.
