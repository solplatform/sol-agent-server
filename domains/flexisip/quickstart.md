# Flexisip Quick Start — installation plan step by step

Quick commands for deploying the exchange server: Flexisip (SIP/IM), Redis registrar, Coturn, MediaRelay, Push (FCM), xmobile-admin, Conference (groups and Meetings), LIME (E2E encryption). Verified on Ubuntu and Debian. Placeholders: `<domain>`, `<public-ip>`, `<private-ip>` (only in `nat` mode), `<server-mode>` (`vps`/`nat`), `<flexisip-password>`, `<admin-password>`.

Each step is a separate self-contained file for RAG.

## Installation Steps

| # | Step | File |
|---|------|------|
| 1 | Server preparation (Docker, packages) | [01-prepare.md](quickstart/01-prepare.md) |
| 1.1 | Docker (Debian 11) | [01-1a](quickstart/01-1a-docker-eol.md), [01-1b](quickstart/01-1b-docker-key.md), [01-1c](quickstart/01-1c-docker-repo.md), [01-1d](quickstart/01-1d-docker-install.md) |
| 1.2 | Go (for building xmobile-admin) | [01-2-go.md](quickstart/01-2-go.md) |
| 2 | MySQL — database and users | [02-mysql.md](quickstart/02-mysql.md) |
| 3 | Redis (Registrar) | [03-redis.md](quickstart/03-redis.md) |
| 4 | Flexisip proxy | [04-flexisip.md](quickstart/04-flexisip.md) |
| 4.1 | TLS certificate (Certbot + Nginx) | [04-1d-tls-certbot.md](quickstart/04-1d-tls-certbot.md) |
| 4.2 | TLS in flexisip.conf | [04-1e-tls-flexisip-config.md](quickstart/04-1e-tls-flexisip-config.md) |
| 5 | Coturn (STUN/TURN; VPS/NAT mode) | [05-coturn.md](quickstart/05-coturn.md) |
| 6 | xmobile-admin (build, systemd) | [06-xmobile-admin.md](quickstart/06-xmobile-admin.md) |
| 6.1 | Geo DB Sypex (SxGeoCity.dat) | [06-1-geo.md](quickstart/06-1-geo.md) |
| 6.2 | TLS for xmobile-admin (:8092) | [06-2a-admin-tls.md](quickstart/06-2a-admin-tls.md) |
| 6.2 | Root admin (login admin) | [06-3b-admin-user.md](quickstart/06-3b-admin-user.md) |
| 7 | Push (FCM) — JSON in tmpfs | [07-push.md](quickstart/07-push.md) |
| 8 | Network (firewall, DNS), ports and client | [08-verify.md](quickstart/08-verify.md) |
| 8.0 | Firewall (UFW) | [08-0-firewall.md](quickstart/08-0-firewall.md) |
| 8.1 | XMobile client (Android) | [08-6-client-app.md](quickstart/08-6-client-app.md) |
| 8.2 | Checking the running server | [08-7-server-check.md](quickstart/08-7-server-check.md) |
| 9 | Chat: Conference (groups, Meetings) + LIME (E2E) | [09-chat.md](quickstart/09-chat.md) |

## checkCommand (installer)

Each step includes a `checkCommand` — a universal command to verify whether the step has been completed.

**How it works:**

- `checkCommand` checks whether the component already exists (by any means — package, container, systemd, process, HTTP response).
- If `exitCode == 0` — the step is skipped (`skipped`, "Already installed").
- If `exitCode != 0` — the step is executed.

**The installer must not break what is already installed:**

- Do not install `docker-ce` over `docker.io` (package conflict).
- Do not overwrite config files without a backup.
- Do not duplicate users/databases (use `IF NOT EXISTS`).
- Do not start a new container if the component is already running.

## After installation

The installer provides a prompt via RAG (`quickstart/08-6-client-app.md`):

Install: https://solplatform.github.io/#apps

Registration credentials:
Login: admin
Password: <admin-password>
Domain: <domain>

Leave all other parameters at their defaults.

The password can be changed later: "Account Settings → Advanced Settings → Change Password".

After completing all steps, verify:

```bash
curl -kfsS https://PLACEHOLDER_ADMIN_HOST/health
redis-cli ping
mysql -u flexisip -p'<flexisip-password>' -e "SELECT COUNT(*) FROM accounts;" xmobile_sip
test -s /dev/shm/firebase-service-account.json && echo firebase_ok
ss -tlnp | grep -E '5060|5061|8092'
```

Logs and server check — [quickstart/08-7-server-check.md](quickstart/08-7-server-check.md).

REGISTER from client (Domain = `<domain>`, Proxy empty) → same-domain call → swipe+push.

## Uninstallation and update

The installer has "Update" (force re-run of step commands) and "Remove" (commands from `quickstart/uninstall/NN-*.md` with confirmation) buttons for each step.
