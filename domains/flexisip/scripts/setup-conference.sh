#!/usr/bin/env bash
# Flexisip conference (group chats + A/V "meetings") for SolAgent quickstart.
# Usage: curl -fsSL https://PLACEHOLDER_SCRIPT_DOWNLOAD_URL/flexisip/setup-conference.sh \
#          | sudo bash -s -- <domain> <public-ip>
# Image 1.2: VP8/libvpx, wake-group-offline + no-ice-conference patches.
set -euo pipefail
DOMAIN="${1:?usage: setup-conference.sh <domain> <public-ip>}"
PUB="${2:?usage: setup-conference.sh <domain> <public-ip>}"
if [ "$(id -u)" -ne 0 ]; then echo "Run as root" >&2; exit 1; fi
case "$PUB" in
  *[!0-9.]*) PUB="$(getent ahostsv4 "$PUB" | awk '{print $1; exit}')" ;;
esac
if ! echo "$PUB" | grep -Eq '^([0-9]{1,3}\.){3}[0-9]{1,3}$'; then
  echo "Cannot resolve public IPv4: $PUB" >&2; exit 1
fi
IMAGE="xmobile-flexisip-conference:1.2"
CONF="/etc/xmobile/flexisip-conference.conf"
DATA="/var/lib/xmobile/flexisip-conference"
LOGS="/var/log/xmobile/flexisip-conference"
rc() {
  if command -v redis-cli >/dev/null 2>&1; then redis-cli "$@";
  else docker exec xmobile-redis redis-cli "$@"; fi
}
if docker ps --format '{{.Names}}' | grep -qx xmobile-flexisip-conference \
  && ss -tln | grep -q ':6064' \
  && [ "$(rc HLEN "fs:conference-focus@${DOMAIN}" 2>/dev/null || echo 0)" = 1 ]; then
  echo "Conference already running for ${DOMAIN}; applying config update"
fi
mkdir -p /etc/xmobile "$DATA" "$LOGS"
if ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
  echo "Loading $IMAGE ..."
  curl -fsSL --connect-timeout 20 --max-time 600 \
    "https://PLACEHOLDER_SCRIPT_DOWNLOAD_URL/flexisip/xmobile-flexisip-conference-1.2.tar.gz" \
    | gunzip | docker load
fi
cat > "$CONF" <<EOF
[global]
log-level=message
syslog-level=error

[conference-server]
enabled=true
transport=sip:127.0.0.1:6064;transport=tcp
conference-factory-uris=sip:conference-factory@${DOMAIN}
conference-focus-uris=sip:conference-focus@${DOMAIN}
outbound-proxy=sip:127.0.0.1:5060;transport=tcp
local-domains=${DOMAIN}
supported-media-types=audio video text
nat-addresses=${PUB}
state-directory=/usr/local/var/lib/flexisip-conference
database-backend=sqlite3
database-connection-string=/usr/local/var/lib/flexisip-conference/conference.db
empty-chat-room-deletion=false

[module::Registrar]
enabled=true
reg-domains=${DOMAIN}
db-implementation=redis
redis-server-domain=127.0.0.1
redis-server-port=6379
EOF
chmod 644 "$CONF"
docker rm -f xmobile-flexisip-conference >/dev/null 2>&1 || true
docker run -d --name xmobile-flexisip-conference --network host --restart unless-stopped \
  --ulimit nofile=65536:65536 \
  -v "$CONF:/usr/local/etc/flexisip/flexisip-conference.conf:ro" \
  -v "$DATA:/usr/local/var/lib/flexisip-conference" \
  -v "$LOGS:/usr/local/var/log/flexisip-conference" \
  "$IMAGE" -c /usr/local/etc/flexisip/flexisip-conference.conf >/dev/null
for _ in $(seq 1 30); do
  ss -tln | grep -q ':6064' && break
  sleep 1
done
if ! ss -tln | grep -q ':6064'; then
  echo "Conference failed to listen on 127.0.0.1:6064" >&2
  docker logs --tail 60 xmobile-flexisip-conference >&2 || true
  exit 1
fi
count="$(rc HLEN "fs:conference-focus@${DOMAIN}" 2>/dev/null || echo 0)"
if [ "$count" != 1 ]; then
  # Stale duplicate focus bindings -> proxy forks an INVITE into several branches.
  rc DEL "fs:conference-focus@${DOMAIN}" "fs:conference-factory@${DOMAIN}" >/dev/null 2>&1 || true
  docker restart xmobile-flexisip-conference >/dev/null
  sleep 5
  count="$(rc HLEN "fs:conference-focus@${DOMAIN}" 2>/dev/null || echo 0)"
fi
if [ "$count" != 1 ]; then
  echo "Conference focus binding count is ${count}, expected 1" >&2
  exit 1
fi
if ! docker inspect -f '{{.HostConfig.Binds}}' xmobile-redis 2>/dev/null | grep -q ':/data'; then
  echo "WARNING: xmobile-redis has no /data volume — the focus binding will be lost on Redis restart; recreate Redis with volume+AOF (quickstart/03-1-run.md)" >&2
fi
echo "OK: conference ${DOMAIN} (port 6064, focus bindings=1, VP8 image 1.2)"
