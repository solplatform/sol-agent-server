Шаг 8: checkCommand (installer)

```bash
curl -sf "https://<catalog>/v1/resolve?domain=<domain>" 2>/dev/null | grep -q primary_external_ip
```

Exit code 0 — каталог возвращает `primary_external_ip`, шаг можно пропустить.

> **Примечание:** Если домен уже зарегистрирован в каталоге — не перезаписывайте; проверьте поля `primary_external_ip`, `turn_enabled`, `lime_server_url`:
> ```bash
> curl -s "https://<catalog>/v1/resolve?domain=<domain>" | python3 -m json.tool
> ```
