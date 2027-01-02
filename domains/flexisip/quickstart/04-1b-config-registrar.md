Step 4: Configuration (Registrar)

Append to `/etc/flexisip/flexisip.conf`:

```bash
sudo tee -a /etc/flexisip/flexisip.conf >/dev/null <<'EOF'

[module::Registrar]
enabled=true
reg-domains=<domain>
db-implementation=redis
redis-server-domain=127.0.0.1
redis-server-port=6379
max-expires=31536000
min-expires=60
max-contacts-by-aor=1
max-contacts-per-registration=1
enable-gruu=true
unique-id-parameters=+sip.instance
EOF
```

`max-expires=31536000` (1 year) — only with persistent Redis (step 3): otherwise a restart loses bindings and the client won't re-register for a year.
