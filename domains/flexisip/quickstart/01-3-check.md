Шаг 1.3: Проверка

```bash
sudo docker run --rm hello-world
docker compose version
docker --version
mysql --version
/usr/sbin/nginx -v
```

`nginx` лежит в `/usr/sbin`, которого нет в PATH non-root SSH — звать по полному пути (или через `sudo`).
