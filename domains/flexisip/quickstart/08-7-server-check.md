Шаг 8: Проверка поднятого сервера

```bash
curl -kfsS https://PLACEHOLDER_ADMIN_HOST/health
systemctl is-active xmobile-admin
sudo docker ps --format '{{.Names}} {{.Status}}' | grep -E 'flexisip|redis'
ss -tlnp | grep -E '5060|5061|8092'
sudo docker logs --tail 100 xmobile-flexisip 2>&1 | grep -E 'REGISTER|ERROR|WARN'
sudo journalctl -u xmobile-admin -n 50 --no-pager
tail -20 ~/.solagent/actions.log 2>/dev/null
```

Ожидаемо: health 200, admin active, контейнеры Up, порты слушают, в логах нет ERROR.
Эти логи — диагностика для LLM, если проверка не прошла.