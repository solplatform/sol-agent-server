Шаг 2: Установка MySQL / MariaDB (вариант A — MySQL)

> **Примечание:** Если MySQL/MariaDB уже установлен — не переустанавливайте. Проверьте `systemctl is-active mysql` (или `mariadb`).

```bash
sudo apt install -y mysql-server
sudo systemctl enable --now mysql
```
