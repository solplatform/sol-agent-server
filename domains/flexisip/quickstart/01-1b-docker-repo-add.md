Шаг 1: Docker (репозиторий, добавление)

```bash
. /etc/os-release
# Auto-detect distro name for Docker repo URL (lowercase)
DISTRO=$(echo "${ID:-ubuntu}" | tr '[:upper:]' '[:lower:]')
CODENAME="${VERSION_CODENAME:-$VERSION_ID}"

# Clean up ALL existing Docker repo files (any distro may have leftovers)
sudo rm -f /etc/apt/sources.list.d/docker*.list
sudo rm -f /etc/yum.repos.d/docker*.repo
sudo rm -f /etc/apt/keyrings/docker.asc
sudo rm -f /etc/pki/rpm-gpg/docker*

# Download Docker GPG key (auto-detect keyring location)
if [ -d /etc/apt/keyrings ]; then
    sudo curl -fsSL https://download.docker.com/linux/${DISTRO}/gpg | sudo gpg --dearmor -o /etc/apt/keyrings/docker.asc
    sudo chmod a+r /etc/apt/keyrings/docker.asc
    SIGNED_BY="/etc/apt/keyrings/docker.asc"
elif [ -d /etc/pki/rpm-gpg ]; then
    sudo curl -fsSL https://download.docker.com/linux/${DISTRO}/gpg | sudo tee /etc/pki/rpm-gpg/docker.gpg >/dev/null
    SIGNED_BY="/etc/pki/rpm-gpg/docker.gpg"
fi

# Add Docker repo (auto-detect package manager)
if command -v apt &>/dev/null; then
    echo "deb [arch=$(dpkg --print-architecture) signed-by=${SIGNED_BY}] https://download.docker.com/linux/${DISTRO} ${CODENAME} stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
    sudo apt update
elif command -v dnf &>/dev/null; then
    sudo dnf config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
    sudo dnf config-manager --setopt downloadonly=1  # just add repo
    sudo dnf makecache
elif command -v yum &>/dev/null; then
    sudo yum-config-manager --add-repo https://download.docker.com/linux/centos/docker-ce.repo
    sudo yum makecache
fi
```

> **Примечание:** `Unable to locate package` у `docker-compose-plugin` — репозиторий не подключён.
