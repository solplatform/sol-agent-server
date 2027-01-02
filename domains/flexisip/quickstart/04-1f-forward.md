Step 4: Forward Module

```bash
sudo tee -a /etc/flexisip/flexisip.conf >/dev/null <<'EOF'

[module::Forward]
enabled=true
default-transport=tcp
add-path=false
filter=!(request.method == 'SUBSCRIBE' && request.uri.domain contains 'linphone.org')
EOF
```

Without `Forward`, Flexisip does not send requests to external domains; `default-transport=tcp` and filter only for SUBSCRIBE linphone.org.
