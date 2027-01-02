Step 4: TLS in flexisip.conf

Append to `/etc/flexisip/flexisip.conf`:

```bash
sudo tee -a /etc/flexisip/flexisip.conf >/dev/null <<'EOF'

[global]
log-level=message
syslog-level=error
unique-id=27f7c5a1e9b84d20
keepalive-interval=20
idle-timeout=7200
transports=sip:<domain>:5060;transport=tcp;maddr=* sips:<domain>:5061;maddr=*;tls-verify-incoming=0;tls-verify-outgoing=0
tls-certificates-file=/etc/flexisip/tls/fullchain.pem
tls-certificates-private-key=/etc/flexisip/tls/privkey.pem
aliases=<domain> <public-ip> localhost
EOF
```

Paths are inside the container; volume mount in `04-2-run.md`.
