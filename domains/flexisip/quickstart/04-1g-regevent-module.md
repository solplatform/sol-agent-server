Step 4: RegEvent Module

```bash
sudo tee -a /etc/flexisip/flexisip.conf >/dev/null <<'EOF'

[module::RegEvent]
enabled=true
filter=request.uri.domain in '<domain>'
regevent-server=sip:127.0.0.1:6065;transport=tcp
EOF
```

`RegEvent` handles `SUBSCRIBE event:reg` (caller registration check by anti-spam PLACEHOLDER_PROD_SERVER). Without it, SUBSCRIBE returns 489, and incoming INVITE gets 403 Caller not registered.
