Шаг 5: Конфигурация

`/etc/turnserver.conf`:

```bash
sudo tee /etc/turnserver.conf >/dev/null <<'EOF'
listening-port=3478
external-ip=<public-ip>
min-port=49152
max-port=49252
no-cli
EOF
```
Для lab за NAT: `external-ip=<public-ip>/<private-ip>`. Для prod: `use-auth-secret` вместо `no-auth`.
