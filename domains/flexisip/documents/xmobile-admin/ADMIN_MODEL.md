# xmobile-admin — data model and permissions

> Admin API + MySQL `xmobile_sip` for subscriber/admin tree. Flexisip SOCI reads passwords from the same table. Catalog DNS — authority on domain account limit.

Related KB files: `ADMIN_API.md`, `ADMIN_GEO.md`, `ADMIN_OPS.md`.

---

## 1. Roles

| Role | SIP Digest | Admin API |
|------|------------|-----------|
| **subscriber** | yes | no |
| **admin** | yes | yes (menu in client, if `/v1/admin/me` returned admin) |

No separate `super_admin` enum. "Super" behavior = **`can_grant_admin_create`** flag: admin can create other admins **and** grant them the right to create admins.

Flags on `accounts`:

- `can_create_admins` — can create child admins;
- `can_grant_admin_create` — can set `can_create_admins` on children.

---

## 2. Branches (`owner_id`)

```
root (owner_id NULL, can_create_admins=1, can_grant_admin_create=1)
 ├── admin A (owner_id=root)
 │    ├── subscriber …
 │    └── admin A1 (owner_id=A)
 └── admin B
```

- Create subscriber/admin: `owner_id` = active admin, or explicit `owner_id` (another admin **in actor's branch** — when UI creates at nested level).
- Delete / demote / change rights: target only **descendant** in actor's branch, never outside.
- Root via API **is not** deleted.

Tree UI loads **one level** at a time (`GET /v1/admin/children`), not full recursive tree.

---

## 3. Admin quotas

`subscriber_quota` limits the number of accounts **in the entire subtree** of the admin (all depths) plus unutilized capacity reserved by direct child admins. Both admin and subscriber count. `NULL` = unlimited.

Definitions:

| Metric | Meaning |
|---------|--------|
| **used** (`subscriber_count`) | all non-deleted **descendants** recursively by `owner_id`, not only direct children |
| **allocated** (`allocated_subscriber_quota`) | by **direct** child admins: sum of `max(0, child.quota − used_under_child)` — remaining reserved capacity |
| **left** | quota − used |
| **free** | quota − used − allocated |

Counting used/allocated only at the top level (direct children) **is not possible**: deep nodes under child admins must be included, otherwise parent remainders are wrong.

**Unlimited:** granting child `NULL` / `clear_quota` is only possible if the actor itself has `subscriber_quota` is NULL. Otherwise `403` / `unlimited_quota_forbidden`.

Creating an account or granting/raising child quota beyond parent **free** → `409` / `subscriber quota exceeded`.

In UI: used / limit / remainders; quota field always present on create/edit admin; "unlimited" control — only if logged-in admin is themselves unlimited.

Optional: `comment` (VARCHAR 512) — note, visible to all admins who have the account in their branch. Flexisip does not use it.

---

## 4. Domain limit (`max_accounts`)

License ceiling for domain accounts lives in the **catalog** (`domain_records.max_accounts`), not in MySQL Admin.

- **Catalog** domain (has row in `domain_records`): Admin **always** checks account-quota at catalog (`managed:true`).
- **Regular** domain (`managed:false`, no row): **no** user limits.
- Catalog not configured/unavailable → fallback `max_accounts=9999` (not `503`).
- `max_accounts <= 0` → no limit.
- Account-quota cache on Admin side: **1 hour**.

**Nesting at domain level:** subadmin quota — part of parent quota and **does not** sum linearly across all admins. Domain "exposure" grows only from:

- **topmost** final quotas (no final quota higher in tree) — each gives `1 + quota` (admin itself + slots under it);
- accounts outside final quotas (infinite branches) — 1 per account.

Creating/raising quota **within** a final branch does not touch domain limit (only parent free). `409 domain_account_limit` — when operation **increases** domain exposure above `max_accounts` or actual account count hits the license.

Existing account list is **not hidden** by quotas (quota is about growth, not visibility).

| Situation | List | Create / grant |
|----------|------|----------------|
| catalog active, operation does not grow over limit | normal | normal |
| operation increases domain exposure above `max_accounts` | normal | `409 domain_account_limit` (+ `domain`, `max_accounts`, `current`, `projected`) |
| catalog domain inactive | empty `accounts` | `403 domain_disabled` |
| catalog unavailable / error | normal (fallback 9999) | normal up to 9999; above `409 domain_account_limit` |
| regular domain (`managed:false`) | normal | normal (no limits) |

Stable codes for client: `domain_account_limit`, `domain_disabled`, `domain_quota_check_failed`.

Catalog access secret — **same** node register-env as Flexisip (do not duplicate hash in Admin env).

---

## 5. MySQL schema (essence)

DB: `xmobile_sip` (utf8mb4).

### `accounts`

One SIP identity `login@domain`.

| Field | Purpose |
|------|------------|
| `domain`, `login` | UNIQUE `(login, domain)` |
| `password` | HA1 hex (MD5 Digest) or cleartext at `algorithm=CLRTXT`; max 128 |
| `algorithm` | `CLRTXT` \| `MD5` \| `SHA-256` (default MD5) |
| `role` | `subscriber` \| `admin` |
| `owner_id` | parent admin; NULL = root |
| `can_create_admins`, `can_grant_admin_create` | see §1 |
| `subscriber_quota` | NULL = unlimited |
| `comment` | optional note |
| `activated` | 0 → REGISTER fails |
| `deleted_at` | soft-delete UTC; SOCI ignores row |

### `admin_sessions`

| Field | Purpose |
|------|---------|
| `token` | CHAR(64), PK |
| `account_id` | FK → accounts |
| `expires_at` | UTC |

Flexisip SOCI (typical query):

```sql
SELECT password, algorithm FROM accounts
WHERE login = :id AND domain = :domain
  AND activated = 1 AND deleted_at IS NULL
```

DB user for Flexisip — **SELECT only** on `accounts`. Admin user — full DML on `xmobile_sip.*`.

---

## 6. Connection with Flexisip: passwords and REGISTER

Password change (self-service or PATCH by admin) writes to the same `accounts` row. Effect on SIP:

1. **Flexisip credential cache** must be disabled: `[module::Authentication] cache-expire=0`. At default `1800` up to half an hour the **old** password is accepted, new gives 403 on REGISTER — API already returned 200, seems "broken".
2. Already registered phone holds **binding in Redis** until next refresh/expiry. UI may still show "registered" — this is **visual**, not a bug: new REGISTER with old password → 401/403, calls do not go through.
3. **Do not** clear Registrar keys (`fs:{login}@{domain}`) on password change. To cut off device immediately — `activated=0` (REGISTER fails immediately).

Self-service password change by subscriber (without admin token): `POST /v1/account/password` — see `ADMIN_API.md`.
