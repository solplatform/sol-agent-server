Step 6: checkCommand (installer)

```bash
curl -skf https://PLACEHOLDER_ADMIN_HOST/health >/dev/null
```

Exit code 0 — xmobile-admin responds with HTTPS 200; step can be skipped. Login `admin` with password `<admin-password>` is verified manually; the SQL upsert in the step updates the password.
