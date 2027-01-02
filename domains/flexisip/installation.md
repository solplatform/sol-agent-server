# XMobile exchange node — installation

Full installation of **exchange node**: Flexisip (SIP/IM), Redis registrar, Coturn, MediaRelay, Push (FCM), flexisip-conference (groups + A/V), LIME (E2E), HTTP file-transfer, xmobile-admin (subscribers/quota/geo).

Target product environment: **VPS/hosting with public IP**. Node behind home NAT/DMZ — lab only; differences noted separately.

Related KB: `FLEXISIP_KB.md`, `ADMIN_MODEL.md`, `ADMIN_API.md`, `ADMIN_GEO.md`, `ADMIN_OPS.md`.

---

## 1. What should be achieved

On one exchange node (minimum):

| Component | Purpose |

| Flexisip | SIP/IM proxy + registrar + router + LIME + conference |

| Redis | Registrar bindings (contacts, conference focus) |

| MySQL/MariaDB `xmobile_sip` | Accounts, HA1, admin tree |

| xmobile-admin `:8092` | Subscriber CRUD, quotas, **Sypex Geo** (IP→city for ads) |

| MediaRelay (in Flexisip) | SDP masquerading / RTP relay |

| Coturn | STUN/TURN for NAT traversal |

| flexisip-conference | Group chats, factory/focus, A/V |

| RegEvent | RFC 3680 for inter-domain FlexisipChat |

| Push (FCM) | Wake clients for calls and messages |

| HTTP file-transfer | Chat attachments (digest, 50 MB limit) |

| Catalog DNS | Resolve IP, `lime_server_url`, `turn_enabled`, `max_accounts` — **artifact, not needed now** |

Client goes to **domain name** (identity); TCP dial — to `primary_external_ip` from catalog. Identity ≠ route.

---

## 2. References

Full step-by-step installation plan moved to separate file: [quickstart.md](quickstart.md).

---

## 3. Requirements

### 3.1. Server

- Linux **amd64**
- Public routable IPv4 (VPS) **or** lab: WAN + DNAT/DMZ to host
- Docker (Flexisip, Redis, Coturn, conference — typical path for lab/prod images)
- MySQL/MariaDB (host or container)
- Go 1.26+ (for building xmobile-admin)
- Python3 + `google-auth` (OAuth FCM v1 on Flexisip host)

### 3.2. Ports (firewall / DNAT)

| Protocol | Port | Service |

| TCP 5060 | SIP | Flexisip registrar/proxy (TCP) |

| TCP 5061 | SIPS | Flexisip TLS (SIPS) |

| UDP 3478 | STUN/TURN | Coturn |

| UDP | 49152–49252 | Coturn relay (expandable) |

| TCP 443 | HTTPS | LIME + file-transfer on identity-domain |

| localhost TCP | 6064 | conference (not external) |

| localhost TCP | 6065 | RegEvent (not external) |

| localhost TCP | 6379 | Redis registrar (**only 127.0.0.1**, do not open outward) |

### 3.3. Domain and catalog

> **Catalog DNS — artifact:** in current scenario not configured or used. Only A-record for identity-domain `<domain>` → server IPv4 needed (needed for Certbot TLS certificate and client login). Parameter `<public-ip>` accepts IPv4 or domain (e.g. `sip.solplatform.pro`) — domain required for SSL/TLS.

- Domain(s) identity registered in catalog (`ours:true`, `active:true`).
- Resolve must have (as ready): `primary_external_ip`, `turn_enabled=true`, `lime_server_url`, if needed `admin_api_url` (empty → client self `https://{domain}:8092`).
- `max_accounts` — license ceiling; Admin reads it via catalog account-quota API.

### 3.4. Secrets (in advance)

- Root/passwords MySQL; user `flexisip` (SELECT only) and app-user Admin.
- Firebase project: `google-services.json` in client; service account JSON for server.
- TLS: leaf with **DNS SAN = domain** (catalog CA for pseudo-domains or LE for "real" — per node policy). Do **not** write IP in certificate.

---

## 4. Work order (recommended)

1. MySQL: schema `xmobile_sip` + users  
2. Catalog: domain, IP, flags  
3. TLS cert/key to node  
4. Coturn: config + run  
5. Redis: run with persistence  
6. Flexisip: config + run + regevent  
7. Conference: build + run  
8. LIME: config + nginx  
9. File-transfer: config + nginx  
10. xmobile-admin: build + run + seed admin  
11. Catalog: `lime_server_url`, `turn_enabled`  
12. E2E checks

Do not enable `fallback-route` and domain-whitelist on INVITE. Cross-domain calls are routed by client via catalog.

---

## 5. MySQL — subscribers

### 5.1. Schema

DB `xmobile_sip` (utf8mb4). Tables:

- **`accounts`** — `login`+`domain` unique; `password` (HA1/CLRTXT); `algorithm`; `role` subscriber|admin; `owner_id`; flags `can_create_admins` / `can_grant_admin_create`; `subscriber_quota`; `comment`; `activated`; `deleted_at`

- **`admin_sessions`** — `token` (PK), `account_id` (FK), `expires_at`

Full semantics of roles/quotas: `ADMIN_MODEL.md`.

### 5.2. DB users

| User | Rights |

| app (Admin) | DML on `xmobile_sip.*` |

| `flexisip` | **SELECT only** on `accounts` |

### 5.3. Seed

First root-admin xmobile-admin (`login='admin'`, `role='admin'`, `owner_id=NULL`, `can_create_admins=1`, `can_grant_admin_create=1`) is created via SQL at step 6 (`quickstart/06-3b-admin-user.md`); xmobile-admin administrator password (`<admin-password>`, also for SolSIP login) is asked from user, in `accounts.password` written HA1 = `MD5('admin:<domain>:<password>')`.

Test subscribers are created via Admin API after it starts.

HA1 for MD5: `MD5(login:domain:password)` — separately for each identity-domain (if one login on multiple domains — multiple rows).

Lab-only rows with domain=IP/alias — not product path; in production domain = name from catalog.

---

## 6. Flexisip proxy

### 6.1. Authentication (SOCI)

```ini
[module::Authentication]
enabled=true
auth-domains=<domain>
realm=
db-implementation=soci
soci-backend=mysql
soci-connection-string=db=xmobile_sip user=flexisip password='…' host=… port=…
soci-password-request=SELECT password, algorithm FROM accounts WHERE login = :id AND domain = :domain AND activated = 1 AND deleted_at IS NULL
cache-expire=0
# lab: digest only on REGISTER; prod filter policy — separate
filter=request.method == 'REGISTER'
available-algorithms=MD5
disable-qop-auth=true
no-403=false
```

`auth-domains=<domain>` required: without it Flexisip silently does not process REGISTER. `realm=` empty → challenge = From-domain.

`cache-expire=0` required: otherwise password change via Admin/self-service looks "broken" for up to ~30 min.

### 6.2. Registrar (Redis)

```ini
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
```

**Redis persistence required:** named volume + AOF (see `quickstart/03-1-run.md`). Redis stores all bindings `fs:<user>@<domain>` and `fs:conference-focus@<domain>` binding; on container restart/recreate without volume they are lost — incoming and groups → 404, and due to `max-expires=31536000` clients do not re-register until opening the app. Flexisip 2.6 does not support Redis password (`redis-server-domain/port/timeout`) — so port published only on `127.0.0.1`. Migration of existing Redis — §10.5.

In `[global]`: **stable** `unique-id` (16 hex). Otherwise pub-GRUU empty → conference 603 Decline.

### 6.3. Router / Push-ready

```ini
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
parent-domain-fallback=false
call-fork-timeout=45
call-fork-current-branches-timeout=45
# Do NOT set fallback-route
```

### 6.4. Forward (without domain whitelist)

```ini
[module::Forward]
enabled=true
default-transport=tcp
add-path=false
filter=!(request.method == 'SUBSCRIBE' && request.uri.domain contains 'linphone.org')
```

`routes-config-path` — only for `conference-focus` / `conference-factory` on foreign domains (domain names, not IP; addresses in container `/etc/hosts` from catalog sync).

### 6.5. MediaRelay

```ini
[module::MediaRelay]
enabled=false
# MediaRelay 2.6: iptables/FLEXISIP and crashes on fork; STUN/TURN — Coturn.
```

### 6.6. RegEvent / regevent

```ini
[module::RegEvent]
enabled=true
filter=request.uri.domain in '<domain>'
regevent-server=sip:127.0.0.1:6065;transport=tcp
```

Separate container `xmobile-flexisip-regevent` (`etnperlong/flexisip:latest --server regevent -c /usr/local/etc/flexisip/flexisip.conf`) listens on `:6065`; it responds to `SUBSCRIBE event:reg` (anti-spam checks caller registration). Without it anti-spam returns `403 Caller not registered`.

### 6.7. Transports / TLS

```ini
[global]
transports=sip:<domain>:5060;transport=tcp;maddr=* sips:<domain>:5061;maddr=*;tls-verify-incoming=0;tls-verify-outgoing=0
aliases=<domain> <public-ip> localhost
```

**Do not use `transports=sip:* sips:*`**: wildcard makes `Agent::isUs(dest)` true for any address, and `module::Forward` responds `482 Loop Detected` on cross-domain requests.

SIPS on 5061; for TCP on 5060 explicitly `transport=tcp` (bare `sip:…:5060` opens UDP+TCP and broke fork on 2.6).

Path/Record-Route advertize **DNS name** of domain matching cert SAN (not bare WAN IP).

Lab behind NAT: bind on LAN, in URI — public identity; hairpin on router gives Contact/STUN artifacts — signaling via `contact-correction` + live TLS flow.

### 6.8. Version

Pin **Flexisip 2.6.x**. Edge 2.7 alpha in lab gave process restart on inter-domain fork.

---

## 7. Coturn

- UDP 3478 + relay range (default ~49152–49252 → ~50 relay-calls per node).
- **Two server modes** (installer asks `<server-mode>` at step 5):
  - `vps` — regular VPS with public IP: `external-ip=<public IPv4>`;
  - `nat` — server behind NAT/DNAT: `external-ip=<public IPv4>/<private IPv4>`.
Public address taken from `<public-ip>` (IPv4 or domain — resolved to IP); private — `<private-ip>` (asked only in `nat` mode).
- Marker `# solagent-mode: <server-mode>` written in `/etc/turnserver.conf`, and `checkCommand` of step 5 verifies it + `turnserver` process. Therefore mode change = "Reset installation" → choose another `<server-mode>` → execute step 5 (TURN config will be rewritten with backup and Coturn restarted); other steps will be skipped by their checkCommand.
- Lab often `no-auth`; **product** — TURN REST / auth-secret, creds not in APK.
- In catalog on **all** working domains `turn_enabled=true` (otherwise "call connects, no audio" on hard NAT).

Client: STUN host = catalog **domain** (resolved to IP); ICE on; default candidate = host (`dont_default_to_stun_candidates`); TURN = home exchange, not callee SIP route.

---

## 8. xmobile-admin

### 8.1. Sources, build and unit

Public source code (minimal tree for build):

```text
https://github.com/solplatform/xmobile-admin
```

On server (Git and Go needed, version not lower than in `go.mod`):

```bash
git clone https://github.com/solplatform/xmobile-admin.git
cd xmobile-admin
# linux/amd64 — typical VPS
go build -o xmobile-admin ./cmd/server
# if main package in different path — see repo README

sudo install -d -m 755 /opt/xmobile/admin
sudo install -m 755 xmobile-admin /opt/xmobile/admin/xmobile-admin
```

Update version:

```bash
cd xmobile-admin
git pull
go build -o xmobile-admin ./cmd/server
sudo install -m 755 xmobile-admin /opt/xmobile/admin/xmobile-admin
sudo systemctl restart xmobile-admin
```

Or download ready binary from [Releases](https://github.com/solplatform/xmobile-admin/releases), if artifact is published.

**Runtime**
- Listens on `:8092`, user `xmobile`, env-file with `MYSQL_DSN`, TLS and geo paths.
- TLS: leaf SAN=domain; read permissions on cert/key for `xmobile` (preferably same files as Flexisip).
- Systemd unit: `ExecStart=/opt/xmobile/admin/xmobile-admin`, `Restart=on-failure`.

Secrets and lab-seed are **not** included in public repo — only example configs and code.

### 8.2. Geo (Sypex) — IP → city for ads

Built-in **local** DB on Admin node: by client IP, country / region / city is determined (and lat/lng if available). Needed for **ad** scenarios (targeting, auto-fill geo in UI), without external Geo API and without runtime geolocation permission on phone.

Stack:

| Artifact | Purpose |

| `SxGeoCity.dat` | binary lookup IP → city (Sypex Geo City, free database) |

| Hierarchy JSON | dropdown: countries → regions → cities (from TSV SxGeo_Info) |

| TSV (`country` / `region` / `city`) | raw material for hierarchy rebuild |

Client: `GET /v1/admin/myip` → own IP → `GET /v1/admin/geo?ip=…` → cached in separate geo-prefs (TTL 24 h). Cascade dropdown: countries → regions by id → cities by id. API details: `ADMIN_GEO.md` / `ADMIN_API.md`.

**Why Sypex:** good RF/CIS accuracy, no license key, no outgoing requests from phone, no third-party API blocks.

#### 8.2.1. Admin Env

| Variable | Meaning |
|------------|--------|
| `GEO_DB_PATH` | absolute path to `SxGeoCity.dat` |
| `GEO_UPDATE_DIR` | directory: `.dat`, hierarchy JSON, TSV, `update.log` |
| `SXGEO_CITY_URL` | city database zip (default — official Sypex) |
| `SXGEO_INFO_URL` | info TSV zip (default — official Sypex) |

Geo directory: owner = Admin process user (`xmobile`), process must read `.dat` and hierarchy on startup and after update.

#### 8.2.2. Initial database installation

1. Create `GEO_UPDATE_DIR`, permissions for Admin user.  
2. Download **SxGeoCity** zip → extract `.dat` → atomically place as `SxGeoCity.dat` (or name from `GEO_DB_PATH`).  
3. Download **SxGeo_Info** zip → TSV to info subdirectory.  
4. Build hierarchy JSON using builder from TSV (country / region / city).  
   - In `city.tsv` English name is a **separate** column (do not confuse with Russian field).  
5. Restart Admin (if no hot-reload of database) — otherwise endpoints return empty/503.  
6. `.dat` size reference **> ~15 MB**; small file = corrupt/incomplete database.

Without `.dat` lookup does not work; without hierarchy — empty dropdown countries/regions/cities (IP lookup may still work).

#### 8.2.3. Database update

Sypex database updated by vendor roughly **monthly**. On node — no less than once per month, otherwise cities "drift" (typical case: IP resolved as capital instead of actual city).

**Methods:**

| Method | How |

| API | `POST /v1/admin/geo/update` with Bearer admin token — downloads zips, rebuilds hierarchy, atomically swaps files |

| Script/oneshot | same offline pipeline: download city zip + info zip → extract `.dat` → builder hierarchy → log in `update.log` |

| Timer | systemd timer (e.g. daily or `OnUnitActiveSec=1d` / cron 1st of month) → same script |

After update:

- files in `GEO_UPDATE_DIR` updated, `update.log` contains success/error;

- if needed `systemctl restart xmobile-admin` (if process holds mmap/old fd);

- client cache 24 h — new city will appear for user after cache expiry or reset of **only** geo-prefs (not full app clear).

Do not interrupt update mid-way: write to temp files and swap atomically (as in standard update script).

#### 8.2.4. What API returns (for acceptance)

```bash
# IP as seen by server (localhost: SAN cert = domain, therefore -k)
curl -kfsS https://PLACEHOLDER_ADMIN_HOST/v1/admin/myip

# Lookup (substitute client's public IP, not RFC1918)
curl -kfsS "https://PLACEHOLDER_ADMIN_HOST/v1/admin/geo?ip=<public-ip>"

# Dropdown
curl -kfsS https://PLACEHOLDER_ADMIN_HOST/v1/admin/geo/countries
curl -kfsS "https://PLACEHOLDER_ADMIN_HOST/v1/admin/geo/regions?country_id=<id>"
curl -kfsS "https://PLACEHOLDER_ADMIN_HOST/v1/admin/geo/cities?region_id=<id>"
```

Loopback and private IPs → **empty** geo (expected). VPN/proxy IPs may resolve "wrong" or to empty — database limitation, not Admin bug.

#### 8.2.5. Product rules (geo)

1. Server-side Sypex only — client **does not** call external Geo API.  
2. Do not request geolocation permission from user.  
3. Client cache TTL 24 h; reset — only geo-prefs, **not** `pm clear` / full clear prefs (wipes accounts and chats).  
4. Empty lookup — normal UX (fields empty), do not crash.  
5. Keep database fresh (≤ about a month).

### 8.3. Admin + Geo check

```bash
curl -kfsS https://PLACEHOLDER_ADMIN_HOST/health
# login → token → GET /v1/admin/me
# POST /v1/admin/subscribers — test subscriber

# Geo
ls -lh "$GEO_UPDATE_DIR"/SxGeoCity.dat          # size adequate
tail -n 20 "$GEO_UPDATE_DIR"/update.log          # last update OK
curl -kfsS "https://PLACEHOLDER_ADMIN_HOST/v1/admin/geo?ip=<public-ip>"
curl -kfsS https://PLACEHOLDER_ADMIN_HOST/v1/admin/geo/countries | head
```

| Symptom | Action |
|---------|--------|
| geo 503 / always empty | no `.dat` or Admin cannot see `GEO_DB_PATH`; restart after installation |
| countries/cities empty, IP lookup ok | no hierarchy JSON — rebuild from TSV |
| "all in Moscow" | outdated database — `POST /geo/update` or timer/script |
| no changes after update | process holds old file — restart Admin |
| client "forgot" geo after debugging | cleared all prefs — restore accounts; for geo only clear geo-prefs |

API model and quotas: `ADMIN_API.md`, `ADMIN_MODEL.md`. After creating subscriber — REGISTER from phone (SOCI).

---

## 9. Push (FCM) — server side

Flexisip sends data-message via **FCM HTTP v1**. Needed: service account JSON, Python `google-auth` on host, Push module in `flexisip.conf`, and JSON **in tmpfs before** Flexisip starts.

Client side (APK, `pn-prid`) not covered here.

### 9.1. Service account JSON
JSON key of Firebase/Google Cloud service account (`type`, `project_id`, `private_key`, `client_email`, …).  

**Project number** (number, not `project_id`) — first segment in `firebase-service-accounts`; installer determines it automatically from service account JSON via Firebase Management API (`projects.get` → `projectNumber`), user does not need to enter anything.

Key is **not** left permanently on disk on SIP node. Working scheme: on each OS boot JSON is fetched again via Admin and written to **tmpfs** (`/dev/shm`), then Flexisip starts.

Where the file itself lives: on DNS host (`xmobile-dns`), in table `firebase_keys.firebase_key_path`

(e.g. `PLACEHOLDER_DEPLOY_PATH/xmobile-flexisip/secrets/firebase-service-account.json`, persistent disk).

SIP node receives its copy only in tmpfs.

JSON source:
- Admin: `GET /internal/firebase-key?domain=<identity-domain>` → `200`, body = raw JSON.

- Auth headers not needed: on `xmobile-dns` side only domain existence is checked.

### 9.2. Tmpfs: path and purpose

| Parameter | Value |

| Host path | `/dev/shm/firebase-service-account.json` |

| FS type | tmpfs (RAM) |

| After reboot | file **disappears** — boot script recreates it |

| Permissions | `chmod 600`, owner = Flexisip process user (or readable by it) |

Why tmpfs: private key does not sit on persistent disk between reboots; less trace in backup/snapshot disk. Price — **required** fetch on every boot **before** proxy start.

Do not commit JSON to git. Do not make world-readable.

```bash
TARGET=/dev/shm/firebase-service-account.json
sudo curl -skf -m 10 "https://PLACEHOLDER_ADMIN_HOST/internal/firebase-key?domain=${DOMAIN}" -o "$TARGET"
sudo chown root:root "$TARGET"
sudo chmod 600 "$TARGET"
```

File must be **root-owned**: `systemd-logind` with `RemoveIPC=yes` deletes from `/dev/shm` files owned by user on logout of their last session.

Empty response or curl error → **do not** start Flexisip (push will be broken by silent auth error).

### 9.3. Pickup after server reboot

`/dev/shm` cleared on reboot. Need systemd **oneshot** that:

1. waits for network and **Admin** (retry curl until `https://PLACEHOLDER_ADMIN_HOST` responds);

2. writes JSON to `/dev/shm/…`;

3. exits successfully only if file is non-empty;

4. after key write, restarts Flexisip (`docker restart xmobile-flexisip`) if proxy in Docker started before unit.

**Race on boot (common cause of push break):** `xmobile-admin` starts listening on `:8092` a second after unit start, and Docker Flexisip container (`restart: unless-stopped`) comes up even before fetch-unit. Without retries `curl` fails (exit 7), no key, and Flexisip goes into restart loop:
`Flexisip::main - Error, caught an unexpected exception: failed to open firebase service account file: /dev/shm/firebase-service-account.json`.

```ini
# /etc/systemd/system/flexisip-fetch-firebase.service
[Unit]
Description=Fetch FCM key into tmpfs
After=network-online.target xmobile-admin.service docker.service
Wants=network-online.target xmobile-admin.service

[Service]
Type=oneshot
RemainAfterExit=yes
TimeoutStartSec=300
ExecStart=/usr/local/sbin/fetch-firebase-key.sh
# script: curl with retries (up to ~120 s) → /dev/shm/firebase-service-account.json,

# root:root 600, exit ≠ 0 if file empty, then docker restart xmobile-flexisip
[Install]
WantedBy=multi-user.target
```

Script `/usr/local/sbin/fetch-firebase-key.sh` (retries + container restart):

```sh
#!/bin/sh
set -e
DOMAIN="<identity-domain>"
T=/dev/shm/firebase-service-account.json
i=0
until curl -skf -m 5 "https://PLACEHOLDER_ADMIN_HOST/internal/firebase-key?domain=${DOMAIN}" -o "$T.tmp" && [ -s "$T.tmp" ]; do
  i=$((i+1)); [ "$i" -ge 60 ] && exit 1; sleep 2
done
mv "$T.tmp" "$T"; chown root:root "$T"; chmod 600 "$T"
docker restart xmobile-flexisip >/dev/null 2>&1 || true
```

Flexisip (if this is systemd-unit, not Docker):

```ini
[Unit]
After=flexisip-fetch-firebase.service
Requires=flexisip-fetch-firebase.service
```

Enable:

```bash
sudo systemctl enable flexisip-fetch-firebase.service
```

**Docker-Flexisip:** container (`restart: unless-stopped`) starts before unit and without key crashes in Restarting — so script itself does `docker restart xmobile-flexisip` after successful fetch. Make sure to mount `/dev/shm` (otherwise Docker creates directory in place of file when file is missing):

```yaml
volumes:
  - /dev/shm:/dev/shm:ro
```

In `flexisip.conf` **inside** container — path matching mount (see right). Process user in container must be able to read file.

Boot order: **docker start → admin → fetch (retries) → key in tmpfs → docker restart Flexisip**.

Check after reboot:

```bash
test -s /dev/shm/firebase-service-account.json && echo ok || echo MISSING
systemctl status flexisip-fetch-firebase.service
docker ps --format '{{.Names}} {{.Status}}' | grep flexisip
```

If `MISSING` — push will not work and Flexisip will be in Restarting until fetch succeeds: `sudo systemctl start flexisip-fetch-firebase.service`.

### 9.4. Flexisip config

```ini
[module::Registrar]
max-expires=31536000

[module::Router]
fork-late=true
call-fork-timeout=45
call-fork-current-branches-timeout=45

[module::PushNotification]
enabled=true
firebase=true
firebase-service-accounts=123456789012:/dev/shm/firebase-service-account.json
```

- **Do not use** `firebase-projects-api-keys` (legacy API disabled).  

- Path — the one seen by **Flexisip process** (in Docker = path inside container).  

- Replace `123456789012` with your **project number**.

### 9.5. Dependency: google-auth

```bash
sudo apt install -y python3-pip
sudo pip3 install --break-system-packages google-auth
```

In proxy docker image — package in image or helper on host, as usual for you.

### 9.6. Server check

```bash
stat /dev/shm/firebase-service-account.json
grep -n firebase-service-accounts /path/to/flexisip.conf

docker logs <flexisip> 2>&1 | grep -iE 'push|firebase|PNR|110 Push|FirebaseV1' | tail -n 40
```

| Symptom | Action |

| FirebaseV1 / auth errors | JSON empty/corrupt; wrong project number; no `google-auth`; permissions on file |

| Push sent, no call | `fork-late=false` or short fork timeout |

| After reboot push gone | no oneshot / `Requires`; Admin unavailable or curl failed |

| After reboot Flexisip `Restarting`, logs show `failed to open firebase service account file` | fetch-unit failed due to race with admin (without retries) → `sudo systemctl start flexisip-fetch-firebase.service` (script will retry fetch and restart container); update script/unit from step 7 |

| 404 on incoming after idle | `max-expires` too small |

Expected cold start: INVITE → FCM ≈ 0.1 s → wake+REGISTER ≈ 10 s → 180.

---

## 10. Conference (groups + A/V)

### 10.1. Image and patches

- Conference image **with VP8** (`libvpx` in runtime) — otherwise A/V breaks.

- Patch **wake offline**: devices `ScheduledForJoining` re-invited on group messages (FCM-wake).

- Patch **no-ICE on focus**: ICE on focus with NAT-clients does not complete; symmetric RTP + `nat-addresses` = node public IP.

### 10.2. Config

- Listen `127.0.0.1:6064`; outbound to local proxy.

- `conference-factory-uris` / `conference-focus-uris` — **all** node domains.

- `state-directory` on **volume** — stable focus uuid (otherwise duplicates in Redis and dead old chats).

### 10.3. Proxy: GRUU + RegEvent

- GRUU on Registrar (§6.2).

- Separate `flexisip --server regevent` on TCP **6065** + `[module::RegEvent]` in proxy — otherwise inter-domain FlexisipChat: 489 Bad Event, room hangs.

- `reg-domains` = only **local** domains.

- Conference routes on foreign: `sips:<domain>:5061` for TLS-accounts.

### 10.4. Client

`conferenceFactoryUri` = `sip:conference-factory@<domain>` (Advanced or brand/catalog default).

### 10.5. OPS after (re)create container

```bash
redis-cli HLEN 'fs:conference-focus@<domain>'   # should be 1
# if more — DEL focus keys by node domains, restart conference
```

Do not switch live A/V rooms to audio-only without clearing conferences in DB — focus crashes.

**Focus disappeared (Redis lost data / no volume):** in `docker logs xmobile-flexisip` — `No contact found for sip:conference-focus@<domain>` and `404 Not Found` on `MESSAGE`/`SUBSCRIBE`; in client — `Unable to send chat message … subscription … errored out` / `NotDelivered` (1:1 works with live binding). Conference-container registers focus **once on startup** (expire ~68 years), does not re-register itself.

```bash
docker restart xmobile-flexisip-conference      # on startup REGISTER focus again
redis-cli HLEN 'fs:conference-focus@<domain>'   # check = 1
```

**Migrating existing Redis to persistent (without losing bindings):**

```bash
docker exec xmobile-redis redis-cli SAVE
docker cp xmobile-redis:/data/dump.rdb /tmp/xmobile-redis-dump.rdb
docker rm -f xmobile-redis
docker volume create xmobile-redis-data
docker run --rm -v xmobile-redis-data:/data -v /tmp:/backup alpine \
  sh -c 'cp /backup/xmobile-redis-dump.rdb /data/dump.rdb'
docker run -d --name xmobile-redis --restart unless-stopped \
  -p 127.0.0.1:6379:6379 -v xmobile-redis-data:/data redis:7
redis-cli dbsize                              # >0: dump.rdb loaded

redis-cli CONFIG SET appendonly yes           # enable AOF, then restart redis

docker restart xmobile-flexisip-conference    # focus re-registers on startup
```

---

## 11. LIME (E2E)

### 11.1. Server

- PHP **lime-server release/1.3** (not C++ SDK).

- HTTPS on **same** identity-domain: `https://{domain}/lime-server/lime-server.php`.

- Separate `lime.*` DNS not needed.

- Digest auth to `accounts` (realm = account domain).

- Multiple domains on same DB: `LIME_LOCAL_DOMAINS`.

- Inter-domain: resolve peer via catalog (`lime_server_url` + primary IP). Partner must be in catalog (`ours/active` + URL); otherwise 401.

- Lab domain behind NAT may publish LIME via **relay** path on VPS node; in catalog still relay URL.

### 11.2. nginx

Linphone appends `;maddr=<ip>` to **path** of HTTP. For LIME location:
- `include fastcgi.conf` + fixed `SCRIPT_FILENAME`;

- **not** `try_files` / snippets that search for file with `;` in name → 404.

### 11.3. Client / catalog

- `lime_server_url` in resolve.

- Client: `limeAlgo=c25519`, LIME enabled.

- Conference from §10 required for group E2E.

### 11.4. Smoke

```bash
curl -sk --resolve <domain>:443:<node-ip> -X POST \
  -H 'From: sip:<user>@<domain>;gr=test' \
  "https://<domain>/lime-server/lime-server.php" -D - -o /dev/null
# expected 401 + WWW-Authenticate: Digest
```

---

## 12. File-transfer

### 12.1. Policy

| Level | Rule |

| Limit | **50 MB** on nginx, PHP and hft **same** (nginx/post slightly above) |

| TTL | 7 days + hourly cleanup tmp |

| Auth | digest; **`AUTH_REALM` = account domain** |

On multi-domain node — separate hft-config (realm) per domain. Wrong realm → eternal 401.

Per-domain logs, storage ≤ 2 days, level MESSAGE = only failures.

### 12.2. Smoke

```bash
# alive and requires auth
curl -sk --http1.1 --resolve <domain>:443:<node-ip> -o /dev/null -w '%{http_code}\n' \
  "https://<domain>/file-transfer/hft.php"
# → 401

# digest upload (lab)
curl -sk --http1.1 --digest -u <login>:<password> \
  -H "From: <sip:<login>@<domain>>" \
  --resolve <domain>:443:<node-ip> -F "File=@/tmp/t.txt" \
  "https://<domain>/file-transfer/hft.php"
# → 200 + XML with URL
```

Vhost edits — from repo template + E2E, not "only on server". Do not leave conf backups in `sites-enabled`.

---

## 13. Catalog — final fields

> **Artifact:** catalog DNS not used now; section left for reference.

After services come up, update domain record:

| Field | Value |

| `primary_external_ip` | node public IP |
| `turn_enabled` | `true` |
| `lime_server_url` | `https://{domain}/lime-server/lime-server.php` (or relay URL) |

| `max_accounts` | license |

| `admin_api_url` | empty or explicit `https://{domain}:8092` |
| `ours` / `active` | true |

Node with dynamic WAN: agent register on boot (force) and watch on resolve divergence.

Pseudo-domains: leaf TLS with SAN=DNS:domain; root CA in client trust store. Limit ~30–50 names per SAN per Flexisip instance.

---

## 14. Client (minimum for acceptance)

Client **SolSIP (XMobile)** — Android client (fork of linphone-android; sources `xrpchange/xmobile`, directory `android/`).

Download app: https://solplatform.github.io/#apps

User invitation (installer issues it via RAG, `quickstart/08-6-client-app.md`):

```
Install: https://solplatform.github.io/#apps

Registration data:

Login: admin

Password: <admin-password>

Domain: <domain>

Leave other parameters as default.

Password can be changed later: "Account Settings → Advanced Settings → Change Password".
```
App login: Domain = identity-domain (`<domain>`), login `admin`, password `<admin-password>` (see §8 / step 6).

Other OS — separate client implementations, documentation is shared (`xmobile`).

On account domain:

1. Domain = identity-domain `<domain>` (not IP).  

3. Same-domain call: audio (ICE/TURN/MediaRelay).  

4. Swipe → incoming via FCM.  

5. `conferenceFactoryUri` → group, message.  

6. LIME: securityLevel EndToEnd on 1:1/group when server available.  

7. Attachment &lt; 50 MB; &gt; 50 MB — meaningful error.  

8. Admin: login → create subscriber → new REGISTER.  

9. Password change (self-service or Admin) → new REGISTER with old password rejected **immediately** (`cache-expire=0`).

Cross-domain: route INVITE to IP of **callee** exchange; STUN/TURN stays home.

---

## 15. Post-installation checklist

```bash
# DNS A-record
dig +short <domain>

# MySQL + Admin
curl -kfsS https://PLACEHOLDER_ADMIN_HOST/health
systemctl is-active xmobile-admin

# Registrar
redis-cli ttl "fs:<user>@<domain>"          # order of year

redis-cli info persistence | grep aof_enabled   # 1 — persistence enabled

docker inspect -f '{{.HostConfig.Binds}}' xmobile-redis  # has xmobile-redis-data:/data

ss -tlnp | grep 6379                        # only 127.0.0.1, NOT 0.0.0.0

# LIME / HFT
# (§11.4 and §12.2 → 401 without credentials)

# Flexisip logs
# SOCI success on REGISTER; Push PNR; no fallback-route / domain whitelist
docker logs --tail 100 xmobile-flexisip 2>&1 | grep -E 'REGISTER|ERROR|WARN'
journalctl -u xmobile-admin -n 50 --no-pager
tail -20 ~/.solagent/actions.log 2>/dev/null
```

Server check by installer: each step checked by `checkCommand`, after

commands execution step goal rechecked; on failure LLM receives command output,

`FailureDiagnostics` (who/where, tools, systemd/docker logs) and documentation

of domain. Manual checklist and logs — `quickstart/08-7-server-check.md`.

### Pitfalls that break "clean" installation

| # | Error | Symptom |

| 1 | `max-expires` ~ hour | 404 on incoming |

| 2 | `fork-late=false` | push exists, no call (503) |

| 3 | `cache-expire=1800` | password "does not change" for half an hour |

| 4 | `turn_enabled=false` | no audio between NAT |

| 5 | MediaRelay off + private ICE host | RTP nowhere |

| 6 | No GRUU / empty unique-id | conference 603 |
| 7 | No RegEvent :6065 | inter-domain chat hangs |

| 9 | nginx limit &lt; hft | 413 before RCS error |

| 10 | Path host ≠ cert SAN | no 180 → 408 |

| 11 | Focus duplicates in Redis | random A/V resets |

| 12 | Conference without libvpx | no VP8 |
| 13 | `fallback-route` / INVITE domain whitelist | fork death / silent drop |
| 14 | LAN IP in `auth-domains` | double 401 on public path |

| 15 | Redis without volume/AOF | Restart/recreate container → bindings and `fs:conference-focus` lost → 404 on incoming and group; volume + AOF (step 3) |

| 16 | Redis `-p 6379:6379` (outward, no password) | RCE/miner on host; only `-p 127.0.0.1:6379:6379`, 6379 closed in firewall |

---

## 16. Security (minimum summary)

- DB and Firebase secrets — mode 600, minimal unix rights.  

- Firebase JSON not in git; only tmpfs + fetch on boot, do not store permanently on disk.  

- Prod TURN with auth; `no-auth` only isolated lab.  

- Anti-spam (check live caller registration) — separate phase after basic stack (`FLEXISIP_KB.md` §11).  

- LIME/HFT logs with SIP-identity: rotation maxage ≤ 2 days.

- Redis registrar: only `127.0.0.1` (do not publish outward; Flexisip 2.6 does not support Redis password), named volume + AOF; 6379 closed in UFW and provider security group; check `ss -tlnp | grep 6379` → only `127.0.0.1`.

---

## 17. What is not in this document

- Step-by-step names of scripts/paths of specific host repo (they change).  

- Building offline conference/Flexisip images on machines without GitLab access.  

- Multi-node Redis failover policy (contacts local to instance; emergency REGISTER on backup — client logic).  

- Full client onboarding UI.

Operational semantics after installation — in `FLEXISIP_KB.md` and `ADMIN_*.md`.

---

## 18. Flexisip installation analysis — check results (2026-12-15)

### 18.1. How Flexisip is installed on working instances

#### <prod-server> (production)
- **Method:** Docker (self-built images)

- **Image:** `xmobile-flexisip:2.6.1-anti-push` (362 MB) — custom image with TrustedInbound + FCM push patches

- **Base image:** built from GitHub (`github.com/BelledonneCommunications/flexisip`) + Linphone SDK (GitLab)

- **Dockerfile:** `deploy-<prod-server>/Dockerfile.flexisip-2.6.1-offline` (offline build from pre-assembled source tree)

- **Launch:** `docker compose up -d` (compose in `<deploy-path>/xmobile-flexisip/deploy-<prod-server>/`)

- **Container dependencies:** Redis :6380, Coturn :3478, conference :6064

- **Systemd unit:** absent (managed via docker compose)

- **Config:** `<deploy-path>/xmobile-flexisip/deploy-<prod-server>/flexisip.conf` (bind-mount into container)

- **Containers:**
  - `<prod-server>-flexisip` — `xmobile-flexisip:2.6.1-anti-push` (proxy)
  - `<prod-server>-flexisip-redis` — `redis:7-alpine`
  - `<prod-server>-flexisip-conference` — `xmobile-flexisip-conference:1.0`
  - `<prod-server>-stun-coturn` — `coturn/coturn:latest`
  - `amnezia-awg2` — VPN (not related to Flexisip)

#### xrp1 (lab)
- **Method:** Docker Compose

- **Image:** `xmobile-flexisip:deb-noble303` (356 MB) — from Linphone apt repo (alpha channel)

- **Services:** Flexisip proxy, RegEvent :6065, Redis :6379, MariaDB :3307, Coturn :3478

- **Build from sources:** `build-flexisip-2.6.1-src/` — pre-assembled offline source tree, build on workstation with GitLab access

### 18.2. Source availability in RF (check 2026-12-15)

| Source | URL | Status | Note |

| **GitHub** | `github.com/BelledonneCommunications/flexisip` | ✅ Available | HTTP 200, clone works |

| **Docker Hub** | `registry-1.docker.io` | ✅ Available | `docker pull` works |

| **GitLab (BC)** | `gitlab.com/belledonne-communications/externals/sofia-sip` | ❌ Blocked | Requires auth, cannot clone |

| **Linphone APT** | `download.linphone.org` | ❌ Blocked | Timeout, unavailable |

| **Docker Hub (web)** | `hub.docker.com` | ✅ Available | HTTP 200 |

### 18.3. Source check results (2026-12-15)

#### Docker images
- `etnperlong/flexisip:latest` — 331 MB, binary `/usr/local/bin/flexisip`, config `/usr/local/etc/flexisip/flexisip.conf`, includes `flexisip`, `flexisip_cli.py`, `flexisip_pusher`

- `leelai/flexisip:latest` — 852 MB, binary `/opt/belledonne-communications/bin/flexisip`, contains `flexisip`, `flexisip_cli.py`, `flexisip_monitor.py`, `flexisip_pusher`, `flexisip_serializer`
#### Build from GitHub
- Clone `github.com/BelledonneCommunications/flexisip` — works

- Submodule `linphone-sdk` (public) — works

- Submodule `sofia-sip` (GitLab BC, private) — **unavailable** without auth

- Conclusion: Build from GitHub **impossible** without access to private GitLab BC

#### `apt install bc-flexisip`
- `download.linphone.org` blocked in RF

### 18.4. Comparison of installation methods

| Criterion | Docker (etnperlong) | Docker (leelai) | GitHub-build | apt bc-flexisip |

| Availability in RF | ✅ | ✅ | ❌ (sofia-sip submodule) | ❌ (linphone.org) |

| Simplicity | ⭐⭐⭐ | ⭐⭐⭐ | ⭐ (needs GitLab) | ⭐⭐⭐ (but unavailable) |

| Image size | 331 MB | 852 MB | N/A | N/A |

| Version | Latest (edge) | Latest | Pinnable | Pinnable |

| Self-built patches | ❌ | ❌ | ✅ | ❌ |

### 18.5. Recommendation

**Most universal and simple way to install Flexisip in RF today:**

#### Option 1: Docker image `etnperlong/flexisip:latest` (Recommended)

**Why:**

- ✅ Docker Hub available in RF

- ✅ Minimal image (331 MB vs 852 MB for leelai)

- ✅ Simple installation: `docker pull` + `docker run`

- ✅ Contains flexisip, flexisip_cli.py, flexisip_pusher, config

**Installation commands:**
```bash
docker pull etnperlong/flexisip:latest

# Launch (port 5060 TCP, 5061 TLS):
docker run -d \
  --name xmobile-flexisip \
  --network host \
  -v /etc/flexisip/flexisip.conf:/usr/local/etc/flexisip/flexisip.conf:ro \
  -v /etc/flexisip/tls:/etc/flexisip/tls:ro \
  etnperlong/flexisip:latest

# Check:
docker logs xmobile-flexisip
ss -tlnp | grep 506
```

#### Option 2: Self-built Docker image (for production)

If custom patches needed (TrustedInbound, FCM push, viaContainsUrlHost):
```bash
# On workstation with GitLab BC access:
cd xmobile-flexisip/deploy-<prod-server>
docker build -f Dockerfile.flexisip-2.6.1-offline -t xmobile-flexisip:2.6.1-push .

# Copy image to server:
docker save xmobile-flexisip:2.6.1-push | ssh root@<server> "docker load"

# Launch:
docker run -d --name xmobile-flexisip --network host \
  -v /etc/flexisip/flexisip.conf:/usr/local/etc/flexisip/flexisip.conf:ro \
  -v /etc/flexisip/tls:/etc/flexisip/tls:ro \
  xmobile-flexisip:2.6.1-push
```

#### Why NOT GitHub-build:

- Submodule `sofia-sip` on GitLab BC is private → without GitLab BC access build is impossible

- System `libsofia-sip-ua-dev` not compatible with CMakeLists.txt (hard `add_subdirectory`)

- Requires CMakeLists.txt modification (not supported)
#### Why NOT `apt install bc-flexisip`:

- `download.linphone.org` blocked in RF (timeout on connection)

### 18.6. What is needed for production installation

1. **Host:** Ubuntu 24.04 with Docker

2. **Image:** `etnperlong/flexisip:latest` for quick start, self-built `xmobile-flexisip:2.6.1-push` for production

3. **Config:** `flexisip.conf` (SOCI/MySQL, Registrar/Redis, Router, PushNotification)

4. **Dependencies:** Redis (registrar), MySQL/MariaDB (SOCI auth), Coturn (STUN/TURN)

5. **TLS:** Leaf certificate with SAN = domain (matches Path/Record-Route)

6. **FCM Push:** tmpfs + fetch on boot (see §9 installation.md)

---

## 19. TLS Certificate (Nginx + Certbot)

Flexisip requires TLS certificate with **SAN = domain** (user identity-domain). Without certificate clients will not connect to SIPS (5061).

### 19.1. Domain request

Request from user **identity-domain** (e.g. `sip.example.com` or `example.com`). Domain must:

- Have **A-record** pointing to server IP

- Be **available on port 80** (HTTP-01 challenge Certbot)

- Match **SAN** in certificate

### 19.2. Install Nginx + Certbot

```bash
sudo apt-get update
sudo apt-get install -y nginx certbot python3-certbot-nginx
```

### 19.3. Obtain certificate

```bash
# Let's Encrypt for domain: RSA + chain ISRG Root X1
# (ECDSA chain YE2/Root YE/ISRG X2 does not pass check on Android 11 / SolSIP)
```

Chain check: `openssl s_client -connect <domain>:5061 -servername <domain>` — last issuer must be `ISRG Root X1`.

Certificate will be saved to:
- **Full chain certificate:** `/etc/letsencrypt/live/<domain>/fullchain.pem`
- **Private key:** `/etc/letsencrypt/live/<domain>/privkey.pem`
- **Full certificate:** `/etc/letsencrypt/live/<domain>/cert.pem`

### 19.4. Auto-renewal

Certbot installs systemd timer for automatic renewal:

```bash
# Check timer status
systemctl status certbot.timer

# Check last renewal
certbot certificates
```

Let's Encrypt certificates are valid for 90 days, Certbot renews 30 days before expiry.
After certificate renewal, it must be copied to the directory mounted in container,

and Flexisip restarted. Easiest — Certbot deploy-hook:

```bash
sudo tee /etc/letsencrypt/renewal-hooks/deploy/flexisip-tls.sh >/dev/null <<'EOF'
#!/bin/bash
set -e
DOMAIN="<domain>"
mkdir -p /etc/flexisip/tls
cp -f "/etc/letsencrypt/live/$DOMAIN/fullchain.pem" /etc/flexisip/tls/
cp -f "/etc/letsencrypt/live/$DOMAIN/privkey.pem" /etc/flexisip/tls/
chmod 644 /etc/flexisip/tls/fullchain.pem
chmod 640 /etc/flexisip/tls/privkey.pem
chgrp xmobile /etc/flexisip/tls/privkey.pem 2>/dev/null || true
docker restart xmobile-flexisip 2>/dev/null || true
systemctl restart xmobile-admin 2>/dev/null || true
EOF
sudo chmod +x /etc/letsencrypt/renewal-hooks/deploy/flexisip-tls.sh
```

### 19.5. Flexisip config
Container mounts `/etc/flexisip/tls:/etc/flexisip/tls:ro` (see `quickstart/04-2-run.md`),

so in `flexisip.conf` specify paths **inside container** — to copied certificates:

```ini
[global]
transports=sip:<domain>:5060;transport=tcp;maddr=* sips:<domain>:5061;maddr=*;tls-verify-incoming=0;tls-verify-outgoing=0
aliases=<domain> <public-ip> localhost
tls-certificates-file=/etc/flexisip/tls/fullchain.pem
tls-certificates-private-key=/etc/flexisip/tls/privkey.pem
```

xmobile-admin uses same files (`/etc/xmobile/xmobile-admin.env`):

```ini
TLS_CERT_FILE=/etc/flexisip/tls/fullchain.pem
TLS_KEY_FILE=/etc/flexisip/tls/privkey.pem
```

Key must be readable by `xmobile` user: `chgrp xmobile /etc/flexisip/tls/privkey.pem && chmod 640 /etc/flexisip/tls/privkey.pem`.

### 19.6. Transports (SIPS on 5061)

In Flexisip 2.6 transports set in `[global]` with `transports` parameter:

```ini
[global]
transports=sip:<domain>:5060;transport=tcp;maddr=* sips:<domain>:5061;maddr=*;tls-verify-incoming=0;tls-verify-outgoing=0
aliases=<domain> <public-ip> localhost
```
`transports=sip:* sips:*` **do not use**: wildcard makes `Agent::isUs()` true for any address → `482 Loop Detected` on forwarding to foreign domain.

No separate `[module::Transports::...]` sections and `tls-required` parameter in 2.6.

Container launch — as in `quickstart/04-2-run.md`, with volume `/etc/flexisip/tls` and `/dev/shm`:

```bash
docker run -d --name xmobile-flexisip --restart unless-stopped --network host \
  -v /etc/flexisip/flexisip.conf:/usr/local/etc/flexisip/flexisip.conf:ro \
  -v /etc/flexisip/tls:/etc/flexisip/tls:ro -v /dev/shm:/dev/shm:ro \
  etnperlong/flexisip:latest
```

Regevent server (`SUBSCRIBE event:reg` for anti-spam PLACEHOLDER_PROD_SERVER) — separate container on `:6065`:

```bash
docker run -d --name xmobile-flexisip-regevent --restart unless-stopped --network host \
  -v /etc/flexisip/flexisip.conf:/usr/local/etc/flexisip/flexisip.conf:ro \
  etnperlong/flexisip:latest --server regevent -c /usr/local/etc/flexisip/flexisip.conf
```

### 19.7. Firewall

Installer configures UFW at step 8 (`quickstart/08-0-firewall.md`). Manually:
```bash
# SSH — required before enable, to not lose access
sudo ufw allow 22/tcp
# SIP TCP (plain) and SIPS TLS
sudo ufw allow 5060/tcp
sudo ufw allow 5061/tcp
# HTTP (Certbot; can close after obtaining certificate) and HTTPS (LIME, file-transfer, Admin)
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
# xmobile-admin
sudo ufw allow 8092/tcp
# STUN/TURN, Coturn relay, MediaRelay
sudo ufw allow 3478/udp
sudo ufw allow 49152:49252/udp
sudo ufw allow 10000:20000/udp
sudo ufw --force enable
sudo ufw status numbered
```
On VPS also open these ports in provider firewall/security group (Yandex Cloud / AWS / etc.) — from inside the server it is not configured.

### 19.8. Verification

```bash
# Certificate valid
curl -sI --resolve <domain>:443:<server-ip> https://<domain> | head -5

# Check SAN
echo | openssl s_client -connect <domain>:5061 -servername <domain> 2>/dev/null | \
  openssl x509 -noout -text 2>/dev/null | grep -A1 "Subject Alternative Name"

# Flexisip listens on 5061
ss -tlnp | grep 5061
```
