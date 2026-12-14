Шаг 2: Установка MySQL / MariaDB (вариант B — MariaDB)

Если `mysql-server` не ставится (например, `E: Unable to locate package` на некоторых Ubuntu-образах) — установите MariaDB (полностью совместим с Flexisip и xmobile-admin):

```bash
sudo apt install -y mariadb-server
sudo systemctl enable --now mariadb
```
