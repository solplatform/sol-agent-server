# xmobile-admin — geolocation

Geolocation by IP — **only** through xmobile-admin and local **Sypex Geo City** database. Client does not call external Geo APIs and **does not** request runtime geolocation permission.

---

## 1. Why Sypex

| Criterion | Choice |
|----------|--------|
| RF/CIS accuracy | high |
| External APIs / keys | none |
| License | not required (free database) |
| Privacy | lookup on own server |
| Update | periodic (API or timer), target once per month |

Lookup format: `SxGeoCity.dat` (v2.2+). For country/region/city dropdown — pre-built hierarchy JSON from TSV (`SxGeo_Info`).

---

## 2. Client flow

1. `GET /v1/admin/myip` → client IP (as seen by server).
2. `GET /v1/admin/geo?ip=…` → `{ country, region, city, lat?, lng? }`.
3. Cache on client (separate geo prefs, TTL **24 h**).

Dropdown (ID-based cascade):

1. `GET /v1/admin/geo/countries` → country spinner.
2. Country selection → `GET /v1/admin/geo/regions?country_id=…`.
3. Region selection → `GET /v1/admin/geo/cities?region_id=…`.

Client-side cascade is robust to order (geo before countries or vice versa). Debounce on manual Spinner selection. Cancel stale requests on selection change.

**Critical:** geo cache reset — only the method that clears **geo-prefs**. Do not use `pm clear` / full `SharedPreferences.clear()` — it wipes accounts, chats, settings.

Local/private IPs (loopback, RFC1918) → empty geo result (expected).

---

## 3. API (response details)

### `GET /v1/admin/myip`

```json
{ "ip": "<client-ip>" }
```

Auth: none.

### `GET /v1/admin/geo?ip=`

Lookup in `SxGeoCity.dat`. Empty result if IP not found (VPN/proxy, etc.) — fields remain empty on client.

Auth: none.

### `GET /v1/admin/geo/list`

Full hierarchy from hierarchy cache (countries → regions → cities).

Auth: none.

### `GET /v1/admin/geo/countries`

```json
{ "countries": [ { "country": "RU" }, … ] }
```

(B client model also uses numeric `id` from hierarchy — see regions/cities by id.)

### `GET /v1/admin/geo/regions`

- `?country=RU` (ISO) or `?country_id=<id>`

```json
{ "regions": [ { "region_id": …, "region": "…" }, … ] }
```

### `GET /v1/admin/geo/cities`

- `?region_id=<id>` or `?country=…&region=…`

```json
{ "cities": [ { "city_id": …, "city": "…" }, … ] }
```

### `POST /v1/admin/geo/update`

Auth: **Bearer admin**. Downloads city zip + info zip, atomically updates `.dat` and hierarchy JSON.

```json
{ "ok": true, "message": "geo database updated successfully" }
```

Env (server):

| Variable | Purpose | Default |
|------------|---------|---------|
| `GEO_DB_PATH` | path to `SxGeoCity.dat` | geo installation directory |
| `SXGEO_CITY_URL` | city database zip | official Sypex URL |
| `SXGEO_INFO_URL` | info TSV zip | official Sypex URL |
| `GEO_UPDATE_DIR` | storage directory | geo installation directory |

---

## 4. Hierarchy cache

TSV sources (important for generator):

| File | Columns (essence) |
|------|----------------|
| `country.tsv` | id, iso, continent, name_ru, name_en, … |
| `region.tsv` | id, region_iso, country_iso, name_ru, name_en, timezone |
| `city.tsv` | id, region_id, name_ru, **name_en**, lat, lng, … |

In `city.tsv` the English name is **not** a Russian name column (generator takes the en-field explicitly).

Node artifacts (logical names):

- `SxGeoCity.dat` — IP lookup;
- hierarchy JSON — dropdown;
- `SxGeo_Info/` — TSV for rebuild;
- `update.log` — update log.

Update: timer (target daily/monthly) or `POST /v1/admin/geo/update`. After `.dat` replacement, the Admin process should see the new database (restart or hot-reload — per node implementation).

---

## 5. Product rules

1. Server-side Sypex only — **no** external geo APIs from client.
2. Update database regularly (not older than about a month).
3. Client cache TTL 24 h.
4. Do not request geolocation permission from user.
5. Empty lookup — not a UX error: fields are empty.
6. Do not mix geo-prefs with full app reset.
