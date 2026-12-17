Шаг 8: Проверка поднятого сервера

```bash
curl -fsS http://PLACEHOLDER_ADMIN_HOST/health
systemctl is-active xmobile-admin
docker ps --format '{{.Names}} {{.Status}}' | grep -E 'flexisip|redis'
ss -tlnp | grep -E '5060|5061|8092'
docker logs --tail 100 xmobile-flexisip 2>&1 | grep -E 'REGISTER|ERROR|WARN'
journalctl -u xmobile-admin -n 50 --no-pager
tail -20 ~/.solagent/actions.log 2>/dev/null
```

Ожидаемо: health 200, admin active, контейнеры Up, порты слушают, в логах нет ERROR.
Эти логи — диагностика для LLM, если проверка не прошла.