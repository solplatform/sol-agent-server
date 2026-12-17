Шаг 4: Auth (SOCI SQL + флаги)

Дописать в секцию `[module::Authentication]`:

```bash
sudo tee -a /etc/flexisip/flexisip.conf >/dev/null <<'EOF'
soci-password-request=SELECT password,algorithm FROM accounts WHERE login=:id AND domain=:domain AND activated=1 AND deleted_at IS NULL
available-algorithms=MD5
disable-qop-auth=true
no-403=false
EOF
```

`realm=` пустой → Digest realm = From-domain; `cache-expire=0` — пароль из Admin действует сразу.