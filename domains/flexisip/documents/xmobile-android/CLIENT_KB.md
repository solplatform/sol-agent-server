# XMobile (Android) — client knowledge base

> Product behavior of the app: login, catalog, TLS, media, files, anti-spam, translation, contacts.
> Server side: `FLEXISIP_KB.md`, `installation.md`. SDK/patches: `CLIENT_SDK.md`.

---

## 1. NO_HACKS (mandatory rule)

No **hidden** network substitution, proxy, transport, realm, NAT in code.

| Prohibited | Allowed |
|-----------|---------|
| Auto-fill Proxy / Outbound IP "to make it work" | Proxy/Outbound **empty** until user fills them |
| Force TCP/TLS over UI selection | Save account's chosen transport |
| Change Domain/Proxy by Wi‑Fi/SSID | Domain = catalog name or explicit IP entered by user |
| Domain = LAN IP "for lab" | Hairpin bypass — **manual** full VPN on phone, not code |
| Silent fallback URL / second proxy | No connection → fix server/network/certs or ask |

STUN/ICE/TURN from catalog on login — **product** rule, not a Proxy hack.

---

## 2. Login and Domain

| Field | Value |
|------|-------|
| **Domain** | name from catalog **or** (lab) explicit public IP of node |
| **Proxy / Outbound** | empty |
| **Transport** | user choice (TCP or TLS) |

**Catalog:** `GET /v1/resolve` → identity remains name; SIP/STUN → `primary_external_ip`.  
Do not change Domain on an already created account "on the fly" — delete and log in again.

Lab: phone in same LAN as server, and Domain = WAN IP → **hairpin**. Broken loopback on router gives peer = router address → registration may "green", call fails. Bypass: **full VPN** on phone (all traffic, including SIP and STUN). Split-tunnel does not fix. Domain/Proxy on LAN IP **not** set.

---

## 3. Catalog: TLS and hop

- Flexisip leaf: only **DNS SAN** pseudo-domain, **not IP**.
- Client trust: catalog root CA in APK asset → `Core.rootCa` on startup.
- TLS hop **always**: `sip:<domain>;transport=tls;maddr=<ip>` — name for CN/SAN, `maddr` for TCP.  
  **Forbidden** `sip:<ip>;transport=tls` → CN-mismatch.
- TCP hop: `sip:<ip>` (no maddr).
- LIME HTTPS: URL from catalog as-is; SDK appends `;maddr=` to **path** HTTP (not host).

Hop code: `SipRegistrarDefaults.createCatalogHopAddress`.

---

## 4. Primary / backup (failover)

`GET /v1/resolve` → primary + backup + `calls_prefer` in one JSON.

| | Primary OK | Primary down |
|---|---|---|
| REGISTER / IM | primary | temporary registrar = backup (`domain+maddr`) |
| Same-domain call | normal hop | same (registrar already backup) |
| Cross-domain call | route → primary callee | route → **reachable backup** callee |

**Why REGISTER on backup:** Contact/`fs-conn-id` is bound to Flexisip instance. Voice-only route to backup with Contact only on primary → **503**.

Emergency mode should not be kept long: while primary TCP is down — catalog refresh no less than **once per minute**; after call via backup — probe after ~60 s. Primary responds again → reset backup routes.

---

## 5. STUN / ICE / TURN

On login and app startup:

- STUN + ICE + TURN = **home** exchange (catalog domain → IP).
- TURN credentials in APK **none** (lab: server `no-auth`).
- Cross-domain: SIP INVITE → IP of **callee** exchange; STUN/TURN stays **home**.
- Default ICE candidate = **host** (`dont_default_to_stun_candidates`), relay = fallback.
- `turn_enabled=false` for domain in catalog → no relay → typical "call connects, no audio".

---

## 6. File transfer (client)

- URL **only** from catalog: `file_transfer_server_url` → usually `https://<domain>/file-transfer/hft.php`.
- Dial via catalog hosts (IP + SNI=domain), like LIME.
- Hardcoded upstream (`files.linphone.org`) and outdated relay path forbidden — sanitizer cleans on Core startup.
- Limit/TTL/realm — on server (50 MB, 7 days, `AUTH_REALM` = domain).
- "Share logs": same hft URL; empty auth POST must give **204**, otherwise SDK does not upload file.

---

## 7. Anti-spam (client)

Classifier: **Blacklist → contacts → server tag → defaults** → `BLOCKED | TRUSTED | UNKNOWN_VERIFIED | UNKNOWN`.  
Rules are bound to **recipient account** (local address of call/room), not "selected" in UI.

| Setting (per-account) | Default | Effect |
|-------------------------|--------|--------|
| Call filter (A) | ON | non-contact calls; on screen — "Blacklisted" |
| Hard auto-reject (B) | OFF | auto-reject + quiet "Missed call from unknown" → To contacts / To blacklist |
| Very hard | OFF | together with B — no notifications |
| Quiet messages from strangers | ON | **1:1 only**; groups not muted |
| Delete unread from strangers | 30 days | **1:1 only** |

**Blacklist** — global for the app (all device accounts).  
**Groups:** only blacklist; "not from contacts" / silence / auto-delete on groups **not** applied (participant added consciously).  
Server header `P-XMobile-Verified` in client — currently **not** read.

Storage: EncryptedSharedPreferences (AES256).

**Call transfer + anti-spam:** target sees incoming from **transferor**. If target has B/blacklist — instant 603, transfer source "button does not work". To test: on target disable B or add transferor to contacts.

---

## 8. Call transfer (UI)

| Selection | Type | SDK |
|-------|-----|-----|
| Another active call | attended | `transferToAnother` |
| Contact from list | blind | `transferTo` |

Mechanism: REFER to current peer → peer calls target → NOTIFY. Conference **not** created.

Toasts: "Call being transferred" → success / failure / after 60 s "no confirmation" (watchdog, if transferor is silent).

Diagnostics: REFER+202 on proxy → INVITE transferor to target → target response (incl. 603 anti-spam).

---

## 9. Contacts: single storage location

Two sources: system contacts (`Native address-book`, `nativeUri`) and local (`Linphone address-book`).

**Invariant:** contact stored in **exactly one** place; in list — once.

- Editor **only built-in** (not system `ACTION_EDIT`).
- Toggle "Save to system contacts" on create and edit.
- Create + toggle ON → only ContactsProvider (local friend will appear after sync).
- Create + OFF → only Linphone book.
- Edit native + OFF → confirmation → first copy to Linphone book, then delete system record (so "Cancel" does not lose contact).
- Before insert — search by SIP/number → update, not duplicate.
- Default toggle on create: **OFF**.

Do not use full clear prefs for "reset" — it wipes accounts/chats.

---

## 10. Quick client diagnostics

| Symptom | Where to look |
|---------|----------------|
| REGISTER 503 on lab Wi‑Fi | hairpin; full VPN; not Proxy→LAN |
| TLS handshake CN-mismatch | hop = domain+maddr, not bare IP |
| Call connects, no audio | `turn_enabled`, ICE relay, home Coturn |
| Files 404/401 | URL from catalog; AUTH_REALM on server |
| New E2E room "spinning" | linphone-sdk version in APK (`CLIENT_SDK.md`) |
| Transfer "does not work" | anti-spam on **target**; REFER/INVITE in logs |
| Duplicate contacts | toggle + insert without dedup (see §9) |
