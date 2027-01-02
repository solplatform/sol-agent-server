Step 1.1b: Docker — Dependencies and GPG Key

```bash
sudo apt install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo chown root:root /etc/apt/keyrings
# Docker key (curl -o, not pipe; chown root:root fixes 0-byte key issue)
sudo curl -fsSL https://download.docker.com/linux/debian/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
```
