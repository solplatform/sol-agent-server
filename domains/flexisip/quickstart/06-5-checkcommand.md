Шаг 6: checkCommand (installer)

```bash
curl -sf http://PLACEHOLDER_ADMIN_HOST/health >/dev/null 2>&1 && test -f /opt/xmobile/admin/.admin_created
```

Exit code 0 — Admin отвечает HTTP 200 и root-admin создан, шаг можно пропустить.
