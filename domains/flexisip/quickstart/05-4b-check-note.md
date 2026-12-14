Шаг 5: Проверка (рекомендации)

> **Примечание:** Если Coturn уже установлен — не перезаписывайте `turnserver.conf` без бэкапа; проверьте `external-ip` и `listening-port`:
> ```bash
> sudo cp /etc/turnserver.conf /etc/turnserver.conf.bak
> # ... вносите изменения ...
> sudo systemctl restart coturn
> ```
