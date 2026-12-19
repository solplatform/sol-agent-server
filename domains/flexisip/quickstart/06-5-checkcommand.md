Шаг 6: checkCommand (installer)

```bash
curl -skf https://PLACEHOLDER_ADMIN_HOST/health >/dev/null
```

Exit code 0 — xmobile-admin отвечает HTTPS 200; шаг можно пропустить. Вход `admin` с паролем `<admin-password>` проверяется вручную; SQL upsert в шаге обновляет пароль.
