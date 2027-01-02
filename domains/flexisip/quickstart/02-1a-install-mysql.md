Step 2: MySQL / MariaDB Installation

```bash
sudo apt install -y mysql-server || sudo apt install -y mariadb-server
sudo systemctl enable --now mysql 2>/dev/null || sudo systemctl enable --now mariadb 2>/dev/null
```
