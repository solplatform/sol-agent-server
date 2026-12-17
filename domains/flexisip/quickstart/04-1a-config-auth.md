Шаг 4: SOCI + Auth

Создать `/etc/flexisip/flexisip.conf`:

```bash
sudo mkdir -p /etc/flexisip
sudo tee /etc/flexisip/flexisip.conf >/dev/null <<'EOF'
[module::Authentication]
enabled=true
auth-domains=<domain>
realm=
db-implementation=soci
soci-backend=mysql
soci-connection-string=db=xmobile_sip user=flexisip password='<flexisip-password>' host=127.0.0.1 port=3306
cache-expire=0
filter=request.method == 'REGISTER'
EOF
```
`auth-domains=<domain>` обязателен (без него REGISTER молчит); `<flexisip-password>` спросить.
