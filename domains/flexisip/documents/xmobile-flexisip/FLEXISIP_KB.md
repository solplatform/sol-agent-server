# Flexisip / XMobile — knowledge base

> Canonical for XMobile server side: proxy, registrar, push, media, chat, LIME, files, anti-spam.

> Repositories: `xmobile-flexisip` (server), `xmobile` (Android), `xmobile-dns` (catalog), `xmobile-admin` (admins/subscribers).

> **Infrastructure solution:** server components in the product — on regular hosting/VPS with publicly routable IP. Node behind home router (NAT/DMZ) — only lab/dev, not target deployment.

---

## 1. Topology and node roles

| Role | Where runs | Typical domains | Scope |

| **VPS node (hosting)** | Public VPS, no NAT on server side | catalog domains (`ours:true`), legacy exchange domains | Proxy, Redis, Conference, LIME, File-transfer, Coturn, Admin API |

| **Lab node (behind NAT)** | Home server, WAN via router (DMZ/forward) | lab catalog domain | Same for development; hairpin/STUN/Contact — special cases |

One lab node; reserve home node **not used**.

### Ports (both node types)

| Protocol | Port | Purpose |
|----------|------|------------|
| TCP | 5060 | SIP |
| TLS | 5061 | SIPS |
| UDP | 3478 | STUN/TURN (Coturn) |
| UDP | 49152–49252 | Coturn relay |
| UDP | 10000–20000 | MediaRelay (Flexisip) |
| localhost TCP | 6064 | flexisip-conference |
| localhost TCP | 6065 | RegEvent (`module::RegEvent`) |
| TCP | 8092 | xmobile-admin API |

On lab node behind router same ports must be forwarded (DMZ or explicit forward). On VPS — hosting firewall.

---

## 2. Product principles (NO_HACKS)

1. **Identity ≠ route.** Domain in UI = name from catalog. IP comes from `GET /v1/resolve`, not substituted in Domain field.
2. **No white lists of domains** for INVITE/MESSAGE. Foreign domain passes same check as own (live registration of caller — §9).
3. **Client routes** cross-domain INVITE via catalog (IP of callee exchange). Proxy **does not** use `fallback-route`.
4. **Catalog is source of truth** for IP, `lime_server_url`, `turn_enabled`, STUN host.
5. **Auth = MySQL (SOCI)** + Admin API. File-only `users.db.txt` — only lab/legacy, not commercial path.

---

## 3. Authentication and subscribers

### 3.1. Flexisip Auth

```ini
[module::Authentication]
db-implementation=soci
soci-backend=mysql
# realm empty → challenge realm = From-domain
filter=request.method == 'REGISTER'   # lab: INVITE/MESSAGE without digest
```

- HA1 = `MD5(user:domain:password)`, separately for each identity-domain.
- Lab: local MariaDB on loopback (separate port from system).
- VPS: host MySQL, same schema `xmobile_sip`.

**Product stack:** MySQL `accounts` + **xmobile-admin** (`:8092`) + Flexisip SOCI — installed together with Flexisip. Without this there is no commercial subscriber management.

### 3.2. Registrar

- Backend: **Redis** (local on each node), **only 127.0.0.1**. MySQL for contacts **not** supported.
- **Persistence required:** named volume + AOF. In Redis — bindings `fs:<user>@<domain>` and `fs:conference-focus@<domain>`; without volume restart/recreate container loses everything (incoming and groups → 404), and at `max-expires=year` clients do not re-register until opening the app. Redis password Flexisip 2.6 does not support → do not publish port outward (`-p 127.0.0.1:6379:6379`).
- `max-expires=31536000` (1 year) — otherwise binding expires in an hour → 404 on incoming.
- `max-contacts-by-aor=1`
- `enable-gruu=true` + `unique-id-parameters=+sip.instance` — **required** for FlexisipChat.
- In `[global]`: stable `unique-id` (16 hex), otherwise pub-GRUU empty → conference responds 603 Decline.

### 3.3. Failover REGISTER

When primary is unavailable, client may do emergency REGISTER on backup. Contacts live in **local** Redis of the node: shared Redis does not revive TCP/`fs-conn-id` of another instance. In current lab backup home-node removed — one lab node.

---

## 4. Catalog DNS and TLS CA

### 4.1. Resolve

```bash
curl -fsS 'https://<catalog-host>/v1/resolve?domain=<domain>'
```

Key fields: `primary_external_ip`, `lime_server_url`, `turn_enabled`, `ours`, `active`.

Node behind dynamic WAN **must** update catalog on IP change (boot → always POST; watch/hourly → POST if resolve diverges). On VPS with permanent IP — per operator policy.

### 4.2. Catalog TLS CA (pseudo-domains)

Own root CA for SIP TLS on catalog domains.

- Certificate = DNS name (`SAN=DNS:<domain>`). **No IP.**
- IP from catalog may change; not written into certificate.
- Client checks domain name, TCP-dial goes to IP from resolve (route).
- Trust: root certificate → APK (`Core.rootCa`).

Operations: issue root CA, issue leaf for domain(s) with SAN, deliver root trust to client APK. Do not include IP in certificate.

**Domain limit per Flexisip instance:** ~30–50 names in one leaf SAN (release/rotation practice). More — separate node or group of domains. `catalog.hosts` per node ≤ ~1000 records.

Real (non-catalog) domains in `domain_records` as pseudo-domains with our CA are **not** added.

---

## 5. Inter-domain (federation)

### 5.1. Model

Each exchange serves its own set of local domains. For lab connection:

- Lab node: lab catalog domain.
- VPS node: working catalog domains + legacy exchange domain.

Flexisip mechanism:

1. `accept-domain-registrations=true`
2. `domain-registrations.conf` — outgoing REGISTER to neighbor node (URI **in angle brackets** `<sip:…>`).

**Policy on Flexisip 2.6 + TLS-clients:** domain-registrations between nodes in lab **disabled** (fork/restart risk). Cross-domain INVITE is routed by **client** via catalog → IP of callee exchange. Do **not** set `fallback-route`.

```ini
[module::Router]
fork-late=true
parent-domain-fallback=false
# do not set fallback-route
call-fork-current-branches-timeout=45
```

### 5.2. Forbidden: domain whitelists in Forward/Router

Filters like `request.uri.domain in '…'` for INVITE **break** local fork: after rewrite R-URI becomes `sip:user@<client-ip>;fs-conn-id=…`, host is no longer registrar domain name.

**Allowed Forward filter (lab):**

```ini
[module::Forward]
filter=!(request.method == 'SUBSCRIBE' && request.uri.domain contains 'linphone.org')
```

`routes-config-path` — only for conference identities (`conference-focus` / `conference-factory`) on foreign domain. Addresses are filled in by `xmobile-dns-sync-hosts` in `/etc/hosts` of containers (host `/etc/hosts` is not replaced).

### 5.3. Client (cross-domain)

| What | Where |
|-----|------|
| REGISTER / same-domain | home registrar IP from catalog |
| Cross-domain INVITE | **callee** exchange IP from catalog |
| STUN/TURN | **home** exchange (each for caller and callee) |

Client: before `inviteAddressWithParams` route is set to callee exchange (`DomainCatalogController.applyRegistrarRouteIfNeeded()`).

### 5.4. Call transfer (REFER)

No separate server setting. Model "transferor calls target":

1. Transferrer sends `REFER` to current peer with `Refer-To: <target>`.
2. Transferor responds 202, holds original call, **itself** dials target (normal outgoing INVITE → registration, federation, push, anti-spam).
3. Progress — via NOTIFY.

Diagnostics by proxy logs:

- no REFER → client did not send;
- REFER without 202 → did not reach transferor (registration/Path/TLS);
- 202 + no INVITE to target → transferor did not process REFER;
- INVITE + 4xx/6xx → refusal on target side (anti-spam/busy/reject);
- INVITE + 408/480 → target did not answer (push/network/device).

`INVITE sip:conference-factory@…` — this is conference, not transfer.

---

## 6. STUN / ICE / TURN / MediaRelay

### 6.1. Product scheme

| Parameter | Value |
|----------|-------|
| STUN host | catalog domain (`entry.domain`), resolved via `catalog.hosts` → `primary_external_ip` |
| Port | UDP 3478 |
| ICE | on |
| TURN | on (`turn_enabled=true` in catalog on **all** working domains) |
| TURN creds in APK | none — Coturn `no-auth` in lab |
| Relay ports | UDP 49152–49252 (~50–80 simultaneous relay-calls per node) |
| MediaRelay | **on** |

```ini
[module::MediaRelay]
enabled=true
force-public-ip-for-sdp-masquerading=true
sdp-port-range-min=10000
sdp-port-range-max=20000
force-relay-for-non-ice-targets=true
```

MediaRelay masks private IPs in SDP (local interfaces, VPN, USB-tether) to node's public IP.

### 6.2. Coturn

- Each exchange has its own Coturn.
- Behind NAT (lab): `external-ip` in `public/private` format (WAN/LAN), otherwise XOR-RELAYED-ADDRESS may be wrong.
- On VPS: `external-ip` = node's public address.

**Capacity:** with ~100 UDP-port pool — ~50 relay slots per node (1–2 allocations per call; both ends on same Coturn → closer to lower bound). Expansion: increase port range in `turnserver.conf` **and** same range on firewall.

**Lab risk:** `no-auth` open to network. In production — TURN REST `use-auth-secret`, creds issued by server/catalog, not APK. Until then — `user-quota` / `total-quota` and port monitoring.

Inter-domain call loads Coturn of **both** home (caller and callee).

### 6.3. Client

- STUN + ICE + TURN without username/password in APK.
- `net.dont_default_to_stun_candidates=1` — default candidate = host, relay = fallback (otherwise media starts via Coturn even when P2P is available).
- For `ours:false` auto-STUN/TURN **not** filled (on foreign domain Coturn may be absent).
- After client update: force-stop → open, so `syncNatPolicyForAllAccounts` applies policy.

### 6.4. Typical failure "call connects, no audio"

Symptom: SIP/SRTP negotiated, RTP not flowing. Often one side has no relay-candidate at `turn_enabled=false` in catalog, and host/srflx do not match (different NATs, same private subnets). Check `turn_enabled` for **both** domains and Coturn liveness from outside (Allocate Success).

### 6.5. Lab behind router (hairpin)

Phone in same LAN calling node's WAN address goes through hairpin: peer/srflx/Contact often show router address, not phone address. This is **not** reason for "no 180" (there usually Path/TLS SAN issue). Signaling relies on `contact-correction` + delivery over live TLS (`fs-conn-id`). Media — via Coturn of home node; do not put router address in Coturn `external-ip` as private.

Public foreign STUN (third-party services) is **forbidden** by project policy.

---

## 7. Push (FCM)

Enabled on primary nodes. On emergency backup client **does not** send `pn-prid`.

```ini
[module::Registrar]
max-expires=31536000

[module::Router]
fork-late=true                    # required: otherwise 503 before wake-REGISTER
call-fork-timeout=45
call-fork-current-branches-timeout=45

[module::PushNotification]
enabled=true
firebase=true
firebase-service-accounts=<project-number>:/etc/flexisip/secrets/firebase-service-account.json
```

**Do not use** legacy `firebase-projects-api-keys`.

On host Flexisip: Python `google-auth` (OAuth refresh for FCM v1). JSON service account → `/etc/flexisip/secrets/` (permissions only for service).

### Timings (lab, cold start after swipe)

INVITE → FCM ≈ 0.1 s → wake + REGISTER ≈ 10 s → 180 Ringing ≈ 11 s. Leave `call-fork-timeout=45`: significantly larger values in lab broke registration of additional SIP accounts.

### Verification

```bash
# binding with push
redis-cli HGETALL 'fs:<user>@<domain>'   # pn-prid / pn-provider, TTL

# logs
docker logs <flexisip> 2>&1 | grep -E 'makePushNotification|PNR|110 Push|fork-late' | tail -n 40
```

| Symptom | Action |
|---------|--------|
| Push sent, no call | `fork-late=false` → enable; otherwise client did not register in time |
| REGISTER without pn-prid | client: FCM token, domain in `push.compatibleDomains`, not backup mode |
| 404 with live account | in live `flexisip.conf` `max-expires` drifted to hour → restore year, restart, check TTL in Redis |
| After Redis restart no `fs:<user>@<domain>` | Redis without volume/AOF → bindings lost; volume + AOF, client re-registers on app open |
| FirebaseV1 / auth errors | `google-auth`, permissions on JSON, correct project number |

Push wakes both **INVITE** and **SIP MESSAGE** (Basic IM). Groups/LIME use same mechanism + conference wake-patch.

---

## 8. Group chat (FlexisipChat) + LIME E2E

**Target host for groups and E2E — VPS node.** Lab node — Basic IM and debugging; groups/E2E deployed on public hosting.

### 8.1. Dependencies

| Function | Server | Client |
|---------|--------|--------|
| Basic 1:1 text | proxy | — |
| Group chat | flexisip-conference `:6064` | `conferenceFactoryUri=sip:conference-factory@<domain>` |
| E2E IM | lime-server HTTPS + conference | `limeServerUrl` + `limeAlgo=c25519` |

### 8.2. Conference

- Image with VP8 (`libvpx`) and offline build (gitlab-submodules from VPS often unavailable).
- **Required patches:**
  - wake offline: devices join in `ScheduledForJoining` on group messages (otherwise FCM does not wake, messages not distributed).
  - no-ICE on focus: ICE on focus behind NAT-clients does not complete; media — symmetric RTP + `nat-addresses`.
- `supported-media-types=audio video text`
- `state-directory` on volume — stable focus uuid. Without this, each container recreate creates new instance-id → duplicates in Redis and "dead" old chats.

**Focus duplicates in Redis** (after container recreate):

```bash
redis-cli HLEN 'fs:conference-focus@<domain>'   # should be 1
# if more — DEL focus keys by node domains and restart conference
```

**Focus registers once on conference-container start** (expire ~68 years, does not re-register itself). If Redis lost data (no volume/AOF, restart, `FLUSHALL`) — `MESSAGE`/`SUBSCRIBE` to `conference-focus@<domain>` → `404 Not Found` (`No contact found`), in client `Unable to send chat message … subscription … errored out` / `NotDelivered` (1:1 works with live binding). Fix: `docker restart xmobile-flexisip-conference`, check `HLEN` = 1; prevention — persistent Redis (volume + AOF).

`conference-factory-uris` / `conference-focus-uris` must list **all** domains served by the node.

### 8.3. LIME

- Vendor: PHP `lime-server` **release/1.3** (not C++ SDK from linphone-sdk).
- Endpoint: `https://{domain}/lime-server/lime-server.php` (catalog field `lime_server_url`).
- HTTPS on catalog domain; separate `lime.*` DNS not needed.
- Inter-domain LIME: server resolves foreign domain via catalog on each request. No static list of foreign domains.
- Federation condition: partner in catalog (`ours:true`, `active:true`, `lime_server_url` + primary IP set). Otherwise HTTP 401 on caller side.
- Multiple domains on same `lime` DB: list in `LIME_LOCAL_DOMAINS` — local key exchange, no federation.
- Lab domain behind NAT may publish LIME via **relay** on VPS node (`/lime-relay/<domain>/…`), in catalog still `ours:true` and relay URL.

**SDK quirk:** Linphone appends `;maddr=<ip>` to **path** of HTTP request. Nginx: `include fastcgi.conf` + fixed `SCRIPT_FILENAME`; **not** `try_files` / snippets that search for file with `;` in name → 404.

### 8.4. RegEvent for inter-domain FlexisipChat

On each node: `flexisip --server regevent` process on TCP 6065 + `[module::RegEvent]` in proxy. Conference subscribes to RFC 3680 `Event: reg` of remote participant. Without RegEvent proxy forks service SUBSCRIBE to phone → 489 Bad Event → room creation hangs.

In conference routes — **only domains** and current transport. For TLS-accounts: `sips:<domain>:5061`, not `sip:<domain>:5060;transport=tcp`. `reg-domains` = only **local** SIP domains (otherwise Router considers foreign as local → 404 before Forward).

Client publishes chat interests to catalog; `xmobile-dns-sync-hosts` pulls peer domains into container `catalog.hosts` (limit ~1000, TTL, without replacing host `/etc/hosts`).

### 8.5. A/V conferences

On VPS stand A/V tested (two clients, audio and video). Three classes of failures already accounted for in image/config:

1. No video codecs in focus image → build with system `libvpx`.
2. Full ICE on focus does not complete → patch to disable ICE on focus, `nat-addresses`, symmetric RTP.
3. Multiple identical focus contacts in Redis → one binding + `state-directory`.

Pitfall: changing `supported-media-types` from video to audio-only with live A/V rooms in DB → focus crash on restart. First finish/delete such conferences.

---

## 9. Anti-spam

### 9.1. Server

Module for checking caller registration (working name `module::TrustedInbound`): on each incoming INVITE/MESSAGE to node subscribers.

1. Normalize `From` → search for live binding in local Redis.
2. Domain is ours, no binding → `unverified`.
3. Foreign domain → node-owner via catalog (pseudo-domain) or RFC 3263 DNS (real SIP domain) → check registration (`SUBSCRIBE Event: reg` / fallback OPTIONS).
4. No data / timeout / node unavailable → `unverified` (**fail-closed**).

**No** concept of "trusted domain" and static allow/deny domain lists. `trusted-hosts` of transport layer (service traffic of nodes) does not affect `From` check.

Modes:

- `strict` (default): `unverified` → 403/486 (call), quiet drop or 403 (MESSAGE).
- `tag`: request passes + header `P-XMobile-Verified: verified|unverified|unverifiable` for client rules.

Additionally (hardening/phases): anti-spoof (check flow/address vs binding, careful with NAT/hairpin), rate-limit fresh accounts, `DoSProtection`.

### 9.2. Client

Unified classifier: blacklist → address book → server tag → default rules → verdict `BLOCKED | TRUSTED | UNKNOWN_VERIFIED | UNKNOWN`.

Calls:

- **A** "smart screen" (default): non-contact calls as usual; action "Blacklist" on incoming screen.
- **B** "hard auto-reject" (per-account, default off): auto-reject non-contacts + quiet notification with "To contacts / To blacklist".
- **Silent** with B: full drop without notifications (attack scenario).

Messages: quiet from strangers (verified); "Not from contacts" section; auto-delete unread `unknownSender` rooms (default 30 days, setting 7/30/90/off).

Blacklist: encrypted storage, same normalizer as book; call from blacklist — auto-reject "Blocked"; message — without notification, mark read and delete.

All anti-spam parameters default **on**, except B and silent. Each is toggleable. Per-account.

Implementation phases: 1 server → 2 client-core (classifier, store, blacklist, settings) → 3 book UX → 4 messages UX → 5 per-user override on server, blacklist sync, rate-limit, anti-spoof.

---

## 10. File transfer

| What | Rule |
|-----|------|
| URL | logical `https://<identity-domain>/file-transfer/hft.php` |
| Dial | TCP to catalog `primary_external_ip`; SNI/Host = domain |
| Limit | **50 MB** at all levels |
| TTL | 7 days + hourly cleanup tmp |
| Auth | digest; `AUTH_REALM` = **account domain** |

Three limit levels **must match**:

| Level | Reference |
|---------|----------|
| nginx | `client_max_body_size` slightly above limit (to hand over to app) |
| PHP | `upload_max_filesize` = limit, `post_max_size` slightly above |
| hft | `fhft_maximum_file_size_in_MB` = limit |

If nginx/PHP less than hft — client sees 413/empty response before normal RCS error. If more — hft returns 400 and logs "file too large".

On node with multiple account domains — **separate** hft-config (and realm) per domain. If `AUTH_REALM` not set, realm taken from `From` raw (with `<>`) → domain in SQL broken → 401.

Per-domain logs, rotation daily / maxage 2 days, level `MESSAGE` (only failures; successful upload/download not written).

Deploy rule: vhost/template edit = re-render from repo + E2E check, not "fix only on server". Do not leave vhost backups in `sites-enabled` (nginx will pick up → conflicting server name).

---

## 11. Logs (general policy)

| Service | Where | Rotation |
|--------|-------|----------|
| Flexisip | docker logs / journal | per host policy |
| LIME | `…/log/lime-server/lime-<domain>.log` (+ access) | daily, rotate 2, **maxage 2** |
| File-transfer | `…/log/…/hft-<domain>.log` | daily, rotate 2, **maxage 2** |
| nginx | standard logrotate | — |

Disable LIME/HFT: `LogLevel::DISABLED` in domain conf (no restart needed). LIME `MESSAGE` level writes SIP identity — hence storage no longer than 2 days.

---

## 12. Checklist and common pitfalls

### Quick health

```bash
# Catalog
curl -fsS "https://<catalog-host>/v1/resolve?domain=<domain>"

# Registrar binding
redis-cli ttl "fs:<user>@<domain>"                    # expected order of year
redis-cli HLEN "fs:conference-focus@<domain>"         # == 1
redis-cli info persistence | grep aof_enabled         # 1 — persistence present
docker inspect -f '{{.HostConfig.Binds}}' xmobile-redis  # xmobile-redis-data:/data
ss -tlnp | grep 6379                                  # only 127.0.0.1

# Push / fork-late
docker logs <flexisip> 2>&1 | grep -iE 'push|firebase|fork-late' | tail

# LIME alive (expected 401 + Digest)
curl -sk --resolve <domain>:443:<node-ip> -X POST \
  -H "From: sip:<user>@<domain>;gr=test" \
  "https://<domain>/lime-server/lime-server.php" -D - -o /dev/null

# File-transfer alive (expected 401, not 404/413)
curl -sk --http1.1 --resolve <domain>:443:<node-ip> -o /dev/null -w '%{http_code}\n' \
  "https://<domain>/file-transfer/hft.php"
```

### Pitfalls

| # | Problem | Solution |
|---|---------|----------|
| 1 | Domain whitelist in Forward for INVITE | Forbidden; only block SUBSCRIBE→linphone.org |
| 2 | `fallback-route` | Do not set on 2.6 (crash / mid-call death) |
| 3 | `fork-late=false` | Push-wake does not make it → 503; keep `true` |
| 4 | `max-expires` ~ hour | Binding dies → 404; year (`31536000`) |
| 5 | `turn_enabled=false` for domain | No relay → no audio on hard NAT |
| 6 | MediaRelay off + private ICE host | RTP to unroutable address → sent>0 received=0 |
| 7 | Duplicates `fs:conference-focus@…` | DEL + restart; `state-directory` on volume |
| 8 | No GRUU / empty `unique-id` | Conference 603 Decline |
| 9 | No RegEvent on :6065 | Inter-domain FlexisipChat hangs (489) |
| 10 | `AUTH_REALM` ≠ account domain | HFT/LIME eternal 401 |
| 11 | nginx/PHP limit < hft | 413 before normal app error |
| 12 | Path/RR host ≠ DNS SAN cert | No 180 → caller 408; advertize DNS name, pin hosts |
| 13 | LAN IP in `auth-domains` | Double 401 on public path; LAN only in aliases/transport |
| 14 | Coturn `external-ip` without private behind NAT | Wrong XOR-RELAYED-ADDRESS |
| 15 | Narrow sdp-port-range with even max | RTCP = RTP+1; make max odd |
| 16 | Junk PSTN/scanner INVITE on lab | Cut on firewall/PBX, not domain whitelist on Flexisip |
| 17 | Conference image without libvpx | No VP8 → A/V breaks |
| 18 | ICE on conference focus | Does not complete with NAT-clients → no-ICE patch |
| 19 | Redis without volume/AOF | Restart/recreate → bindings and `fs:conference-focus` lost → 404 on incoming/groups; volume + AOF |
| 20 | Redis `-p 6379:6379` outward | Redis without password → RCE/miner; only `-p 127.0.0.1:6379:6379` |

### Versions (lab reference)

- Flexisip: **2.6.x** (pin; 2.7 alpha in lab gave process restart on inter-domain fork).
- Conference: image with VP8 + wake/no-ICE patches.
- LIME server: **release/1.3**.

---

## 13. External links

| Topic | Where |
|------|-------|
| Flexisip Configuration | [wiki](https://wiki.linphone.org/xwiki/wiki/public/view/Flexisip/) |
| Conference server | [wiki](https://wiki.linphone.org/xwiki/wiki/public/view/Flexisip/Conference%20server/) |
| Push notifications (Flexisip) | [wiki](https://wiki.linphone.org/xwiki/wiki/public/view/Flexisip/Core%20servers/Configuration/Push%20notifications/) |
| Authentication (SOCI) | [wiki](https://wiki.linphone.org/xwiki/wiki/public/view/Flexisip/Core%20servers/Configuration/Authentication/) |

---

## 14. Backlog (server side)

1. Anti-spam phase 1 — caller registration check module (strict+tag), DoSProtection, federation and spoof regression.
2. Anti-spam phases 2–4 — client (classifier, blacklist, UX).
3. TURN auth (remove open `no-auth` from public Coturn).
4. Per-user antispam override (Admin API), blacklist sync between devices.
5. Expand Coturn port pool as concurrent relay load grows.
6. Brand/catalog defaults: `conferenceFactoryUri` and `lime_server_url` without manual Advanced configuration.
