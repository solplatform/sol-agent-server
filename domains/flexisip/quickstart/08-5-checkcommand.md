Шаг 8: checkCommand (installer)

```bash
test -f /etc/xmobile/.net_configured && sudo ufw status 2>/dev/null | grep -q 'Status: active' && getent ahostsv4 <domain> >/dev/null
```

Exit code 0 — firewall настроен (маркер `.net_configured`), UFW активен, A-запись `<domain>` резолвится (домен обязателен для TLS); шаг можно пропустить. Иначе установщик настроит UFW и проверит порты/сервисы.
