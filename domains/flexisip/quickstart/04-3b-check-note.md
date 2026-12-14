Шаг 4: Проверка (рекомендации)

> **Примечание:** Если Flexisip уже установлен — не перезаписывайте конфиг без бэкапа; проверьте `flexisip.conf` и перезапустите только при изменении:
> ```bash
> sudo cp /etc/flexisip/flexisip.conf /etc/flexisip/flexisip.conf.bak
> # ... вносите изменения ...
> sudo systemctl restart flexisip
> ```
