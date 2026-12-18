# Flexisip — диагностика

Симптом → проверки:
- Нет 5060/5061/8092: `ss -tlnp | grep -E '5060|5061|8092'; docker ps -a`
- Не стартует: `docker logs --tail 100 xmobile-flexisip; docker ps -a`
- Admin недоступен: `curl -kfsS https://PLACEHOLDER_ADMIN_HOST/health; journalctl -u xmobile-admin -n 50 --no-pager`
- Нет звонков: `docker logs --tail 100 xmobile-flexisip | grep -E 'REGISTER|INVITE|ERROR'; docker logs --tail 50 xmobile-flexisip-regevent`
- Redis/MySQL: `redis-cli ping; mysqladmin ping`
- TLS: `/etc/flexisip/tls/`, `nginx -t`

Чек-лист: `08-7-server-check.md`, `installation.md` §15, §18.