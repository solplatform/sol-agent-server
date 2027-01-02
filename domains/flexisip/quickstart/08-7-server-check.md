Step 8: Checking the running server

```bash
curl -kfsS https://PLACEHOLDER_ADMIN_HOST/health
systemctl is-active xmobile-admin
sudo docker ps --format '{{.Names}} {{.Status}}' | grep -E 'flexisip|redis'
ss -tlnp | grep -E '5060|5061|8092|6065'
sudo docker logs --tail 100 xmobile-flexisip 2>&1 | grep -E 'REGISTER|INVITE|ERROR'
sudo docker logs --tail 50 xmobile-flexisip-regevent 2>&1 | tail -20
sudo journalctl -u xmobile-admin -n 50 --no-pager
tail -20 ~/.solagent/actions.log 2>/dev/null
```

Expected: health 200, admin active, containers Up, ports listening, no ERROR.
