Step 5: TURN Configuration

Mode `<server-mode>`: `vps` — `<public-ip>` (IPv4 or domain, resolvable); `nat` — `<public-ip>/<private-ip>`.

```bash
set -e
MODE="<server-mode>"
PUB="<public-ip>"
case "$PUB" in *[!0-9.]*) PUB="$(getent ahostsv4 "$PUB" | awk '{print $1; exit}')" ;; esac
EXT="$PUB"
if [ "$MODE" = "nat" ]; then EXT="$PUB/<private-ip>"; fi
sudo cp -a /etc/turnserver.conf{,.bak} 2>/dev/null || true
sudo tee /etc/turnserver.conf >/dev/null <<EOF
listening-port=3478
external-ip=$EXT
min-port=49152
max-port=49252
no-cli
# solagent-mode: $MODE
EOF
```
