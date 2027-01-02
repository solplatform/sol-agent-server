# xmobile-admin — runtime and integration

Admin API is installed **on each exchange node together with Flexisip** (or on shared DB branch). Without Admin + MySQL + SOCI there is no commercial subscriber management.

---

## 1. Role in stack

| Component | Purpose |

| xmobile-admin `:8092` | admin tree, self-service password, geo, proxy firebase-key |

| Flexisip SOCI | Digest REGISTER from same `accounts` |

| Catalog DNS | `max_accounts`, firebase-key, resolve; secret — register-env node |

Client by default builds Admin URL as `https://{domain}:8092`. Override in catalog (`admin_api_url`) optional; empty → same default.

TLS: catalog leaf (DNS SAN = domain), if possible **same** cert/key as SIPS Flexisip (one source, no copies). Admin process user must be able to read key files.

---

## 2. Process and ports

- Listens on **8092** (HTTPS when `TLS_*` set).
- Systemd unit: system user `xmobile`, `Restart=on-failure`.
- Additionally connects to catalog register-env (read-only), so as not to duplicate `XMOBILE_DNS_*` / access hash in admin-env.

Health:

```bash
curl -kfsS https://PLACEHOLDER_ADMIN_HOST/health
# localhost: SAN cert = domain, therefore -k
```

---

## 3. Environment variables (admin)

| Variable | Meaning | Default / note |

| `MYSQL_DSN` | MySQL DSN | required |

| `SESSION_TTL_HOURS` | admin session TTL | `12` |

| `GEO_DB_PATH` | `SxGeoCity.dat` | geo installation path |

| `TLS_CERT_FILE` / `TLS_KEY_FILE` | HTTPS | same as Flexisip if possible |

| `CORS_ALLOW_ORIGINS` | CORS | optional |

| `SXGEO_CITY_URL` / `SXGEO_INFO_URL` | Sypex update URLs | official Sypex |

| `GEO_UPDATE_DIR` | geo artifacts directory | installation path |

**Do not** put DNS access hash in admin-env: read from **node register-env** (shared with Flexisip/catalog agent).

---

## 4. MySQL: users

| User | Rights |

| app (Admin) | SELECT/INSERT/UPDATE/DELETE on `xmobile_sip.*` |

| flexisip | **SELECT only** on `xmobile_sip.accounts` |

Schema: `ADMIN_MODEL.md` §5. Seed lab accounts — outside RAG; HA1 = `MD5(login:domain:password)` at `algorithm=MD5`.

Flexisip:

```ini
[module::Authentication]
db-implementation=soci
soci-backend=mysql
soci-connection-string=db=xmobile_sip user=flexisip password='…' host=… port=…
soci-password-request=SELECT password, algorithm FROM accounts WHERE login = :id AND domain = :domain AND activated = 1 AND deleted_at IS NULL
cache-expire=0
```

`cache-expire=0` required for predictable password change (see `ADMIN_MODEL.md` §6).

---

## 5. Geo runtime

- DB files and hierarchy in geo installation directory; owner — `xmobile` user.
- Timer/oneshot: periodic Sypex update + hierarchy rebuild (see `ADMIN_GEO.md`).
- Empty or corrupt DB → geo endpoints degrade (empty responses / 503) — check `.dat` size and update log, then restart Admin if needed.

---

## 6. Firebase key for Push

Flexisip on startup may request from Admin `GET /internal/firebase-key?domain=…` (catalog auth hash), save JSON to tmpfs and specify path in `firebase-service-accounts`. Admin only proxies catalog; catalog secret is one per node.

---

## 7. Typical failures

| Symptom | Where to look |

| Admin does not start | `MYSQL_DSN`, DB availability, port 8092 occupied, service journal |

| `admin` login → 401 `invalid credentials` ("login or password incorrect") | no row `login='admin' AND domain='<domain>'` (`deleted_at IS NULL`) or `password` ≠ `MD5('admin:<domain>:<password>')`; recreate password with SQL-upsert from `quickstart/06-3b-admin-user.md`, check `POST /v1/admin/login` |

| `admin` login → 403 `not an admin` | `accounts.role != 'admin'` or `activated=0` → same SQL-upsert (`quickstart/06-3b-admin-user.md`) |

| REGISTER 403 after password change | `cache-expire` for Flexisip ≠ 0 |

| 409 on subscriber creation | branch quota or `domain_account_limit` / catalog |

| 503 create, empty list | catalog unavailable (`domain_quota_check_failed`) |

| Geo empty | DB not loaded; private IP; outdated `.dat` |

| TLS on 8092 | user `xmobile` permissions on cert/key; SAN = domain |

| Binary "file format" | need linux/amd64 ELF |

---

## 8. Logical layout on node

```
/opt/xmobile/admin/          # binary, geo/, helper scripts
/etc/xmobile/                # admin.env (DB/TLS paths secrets)
/etc/…-dns-register.env      # catalog secret (shared, not hash copy in admin.env)
```

Exact paths on a specific host are set by the operator; for RAG the roles of directories matter, not home directories.
