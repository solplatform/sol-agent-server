Шаг 6: checkCommand (installer)

```bash
curl -skf https://PLACEHOLDER_ADMIN_HOST/v1/admin/login -d '{"domain":"<domain>","login":"admin","password":"<admin-password>"}' | grep -q token
```

Exit code 0 — xmobile-admin принял вход `admin` с паролем `<admin-password>`; шаг можно пропустить. Если вход не удался, SQL upsert в шаге обновит пароль.
