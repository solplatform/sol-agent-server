# xmobile-admin — HTTP API

Base: `https://{domain}:8092` (catalog leaf cert, DNS SAN = domain). If TLS not set — plain HTTP possible (lab). Times — UTC ISO-8601.

Errors: `{ "error": "…", "code": "…" }` on 4xx/5xx (some responses only have `error`).

Rights and quota model: `ADMIN_MODEL.md`. Geo details: `ADMIN_GEO.md`.

---

## 1. Utilities

| Method | Path | Auth | Notes |
|--------|------|------|-------|
| GET | `/health` | none | liveness |
| GET | `/v1/admin/myip` | none | Client IP from request → `{ "ip": "…" }` |

---

## 2. Admin Auth

`POST /v1/admin/login`

```json
{ "domain": "<domain>", "login": "admin", "password": "…" }
```

→ `{ "token", "expires_at", "me" }`

Next: `Authorization: Bearer <token>` or `X-Admin-Token`.

| Method | Path | Notes |
|--------|------|-------|
| POST | `/v1/admin/logout` | token invalidation |
| GET | `/v1/admin/me` | current admin + capabilities; has `subscriber_count`, `allocated_subscriber_quota` |

Session TTL is set by env (`SESSION_TTL_HOURS`, default 12).

---

## 3. Self-service password change (subscriber)

`POST /v1/account/password` — **without** admin token. Owner proves with current password (subscribers do not log in to Admin API).

```json
{
  "domain": "<domain>",
  "login": "100",
  "current_password": "old",
  "new_password": "new"
}
```

→ `200 { "ok": true }`

Writes the same `password` + `algorithm` columns as admin PATCH. Flexisip reads via SOCI — see `ADMIN_MODEL.md` §6 (`cache-expire=0`).

| Status | Error | Meaning |
|--------|-------|---------|
| 400 | `domain, login, current_password, new_password required` | empty field |
| 400 | `new_password too long` | > 128 (column length) |
| 401 | `invalid credentials` | no account or wrong current password (counts as failed attempt) |
| 403 | `account disabled` | password correct, account disabled (check after match) |
| 429 | `too many attempts` | > 10 failures for `domain/login` from one IP in 10 min; counter resets on success |
| 500 | `update failed` | DB |

---

## 4. Tree and accounts

Prefer `GET /v1/admin/children` (one level). Search/pagination not yet available.

| Method | Path | Notes |
|--------|------|-------|
| GET | `/v1/admin/children?parent_id=` | direct children of `parent_id` (default: self); `child_count`; also `parent_subscriber_count`, `parent_allocated_subscriber_quota` |
| GET | `/v1/admin/branch` | full recursive tree (legacy; gated) |
| POST | `/v1/admin/subscribers` | `{login, password, domain?, owner_id?}` — `owner_id` in actor's branch |
| PATCH | `/v1/admin/subscribers/{id}` | `{password?, activated?}` |
| DELETE | `/v1/admin/subscribers/{id}` | soft-delete in branch |
| POST | `/v1/admin/admins` | child admin; rights/quota |
| PATCH | `/v1/admin/admins/{id}` | rights, quota, demote, password |
| DELETE | `/v1/admin/admins/{id}` | soft-delete in branch |

In account responses: `subscriber_quota`, `subscriber_count` (all descendants), `comment`, `child_count` (direct children). `allocated_subscriber_quota` — **remaining** reserved capacity of direct child admins.

### POST `/v1/admin/admins`

```json
{
  "login": "ops1",
  "password": "…",
  "can_create_admins": false,
  "can_grant_admin_create": false,
  "subscriber_quota": 50
}
```

- Actor needs `can_create_admins`.
- Setting child `can_create_admins` / `can_grant_admin_create` — only if actor has `can_grant_admin_create`.
- Skipping `subscriber_quota` (unlimited) — only if actor itself is unlimited; otherwise `403` / `unlimited_quota_forbidden`.

### PATCH `/v1/admin/admins/{id}`

```json
{
  "can_create_admins": true,
  "can_grant_admin_create": false,
  "subscriber_quota": 10,
  "clear_quota": false,
  "activated": true,
  "password": "optional-new",
  "demote_to_subscriber": false
}
```

- `clear_quota: true` — only unlimited actor.

Domain and branch quotas: `ADMIN_MODEL.md` §3–4. Typical 409s: `subscriber quota exceeded`, `domain_account_limit`.

---

## 5. Geo (brief)

Without auth (except update):

| Method | Path | Notes |
|--------|------|-------|
| GET | `/v1/admin/geo?ip=` | lookup IP → country/region/city |
| GET | `/v1/admin/geo/list` | full hierarchy from hierarchy cache |
| GET | `/v1/admin/geo/countries` | country list (dropdown) |
| GET | `/v1/admin/geo/regions?country=` or `?country_id=` | regions |
| GET | `/v1/admin/geo/cities?country=&region=` or `?region_id=` | cities |
| POST | `/v1/admin/geo/update` | **auth** — download Sypex + rebuild hierarchy |

Details, client cache, rules: `ADMIN_GEO.md`.

---

## 6. Internal: Firebase key

`GET /internal/firebase-key?domain=<domain>`

Proxy to catalog `/v1/domains/firebase-key`. Catalog credentials — from node register-env (same file as Flexisip).

| Status | Error | Meaning |
|--------|-------|---------|
| 400 | `domain parameter required` | no param |
| 503 | `DNS URL not configured` | no catalog URL in env |
| 503 | `DNS unavailable` | catalog unavailable |

Success: 200, body = JSON service account (as firebase-service-account.json).

Purpose: on startup, the Flexisip node fetches the FCM key and stores it in tmpfs (chmod 600) for `module::PushNotification`.
