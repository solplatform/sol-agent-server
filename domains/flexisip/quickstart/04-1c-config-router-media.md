Step 4: Configuration (Router + NAT + modules)

Append to `/etc/flexisip/flexisip.conf`:

```bash
sudo tee -a /etc/flexisip/flexisip.conf >/dev/null <<'EOF'

[stun-server]
enabled=false

[module::DoSProtection]
enabled=false

[module::SanityChecker]
enabled=true

[module::NatHelper]
enabled=true
nat-traversal-strategy=contact-correction

[module::Router]
enabled=true
fork-late=true
call-fork-timeout=45
call-fork-current-branches-timeout=45
parent-domain-fallback=false

[module::MediaRelay]
enabled=false
EOF
```
STUN — Coturn; MediaRelay 2.6 is disabled (iptables/segfault on fork).
