Шаг 8: checkCommand (installer)

```bash
sudo ufw status|grep -qw active&&getent ahostsv4 <domain>
```

Exit code 0 — UFW активен, A-запись `<domain>` резолвится (домен обязателен для TLS); шаг можно пропустить. Иначе установщик настроит UFW и проверит порты/сервисы.
