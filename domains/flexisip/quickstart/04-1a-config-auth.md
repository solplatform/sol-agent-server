Шаг 4: SOCI + Auth

`/etc/flexisip/flexisip.conf` (создать):

```bash
sudo mkdir -p /etc/flexisip
sudo tee /etc/flexisip/flexisip.conf >/dev/null <<'EOF'
[SOCI]
enabled=true
[module::Authentication]
db-implementation=soci
soci-backend=mysql
soci-connection-string=db=xmobile_sip user=flexisip password='<flexisip-password>' host=127.0.0.1 port=3306
soci-password-request=SELECT password,algorithm FROM accounts WHERE login=:id AND domain=:domain AND activated=1 AND deleted_at IS NULL
cache-expire=0
filter=request.method == 'REGISTER'
EOF
```
`<flexisip-password>` — спросить (request_user_input).
