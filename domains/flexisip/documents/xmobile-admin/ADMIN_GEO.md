# xmobile-admin — геолокация

Геолокация по IP — **только** через xmobile-admin и локальную базу **Sypex Geo City**. Клиент не ходит во внешние Geo API и **не** запрашивает runtime-permission на геолокацию.

---

## 1. Зачем Sypex

| Критерий | Выбор |
|----------|--------|
| Точность РФ/СНГ | высокая |
| Внешние API / ключи | нет |
| Лицензия | не требуется (бесплатная база) |
| Приватность | lookup на своём сервере |
| Обновление | периодически (API или timer), ориентир раз в месяц |

Формат lookup: `SxGeoCity.dat` (v2.2+). Для dropdown стран/регионов/городов — pre-built hierarchy JSON из TSV (`SxGeo_Info`).

---

## 2. Поток клиента

1. `GET /v1/admin/myip` → IP клиента (как его видит сервер).
2. `GET /v1/admin/geo?ip=…` → `{ country, region, city, lat?, lng? }`.
3. Кэш на клиенте (отдельные prefs гео, TTL **24 ч**).

Dropdown (ID-based cascade):

1. `GET /v1/admin/geo/countries` → spinner стран.
2. Выбор страны → `GET /v1/admin/geo/regions?country_id=…`.
3. Выбор региона → `GET /v1/admin/geo/cities?region_id=…`.

Каскад на клиенте устойчив к порядку (geo раньше countries или наоборот). Debounce на ручной выбор Spinner. Отмена устаревших запросов при смене выбора.

**Критично:** сброс кэша гео — только метод, чистящий **geo-prefs**. Нельзя `pm clear` / полный `SharedPreferences.clear()` — сотрёт аккаунты, чаты, настройки.

Локальные/частные IP (loopback, RFC1918) → пустой geo-результат (ожидаемо).

---

## 3. API (детали ответов)

### `GET /v1/admin/myip`

```json
{ "ip": "<client-ip>" }
```

Auth: нет.

### `GET /v1/admin/geo?ip=`

Lookup в `SxGeoCity.dat`. Пустой результат, если IP не найден (VPN/proxy и т.п.) — поля остаются пустыми на клиенте.

Auth: нет.

### `GET /v1/admin/geo/list`

Полная иерархия из hierarchy-кэша (countries → regions → cities).

Auth: нет.

### `GET /v1/admin/geo/countries`

```json
{ "countries": [ { "country": "RU" }, … ] }
```

(В клиентской модели также используют numeric `id` из hierarchy — см. regions/cities по id.)

### `GET /v1/admin/geo/regions`

- `?country=RU` (ISO) или `?country_id=<id>`

```json
{ "regions": [ { "region_id": …, "region": "…" }, … ] }
```

### `GET /v1/admin/geo/cities`

- `?region_id=<id>` или `?country=…&region=…`

```json
{ "cities": [ { "city_id": …, "city": "…" }, … ] }
```

### `POST /v1/admin/geo/update`

Auth: **Bearer admin**. Скачивает city zip + info zip, атомарно обновляет `.dat` и hierarchy JSON.

```json
{ "ok": true, "message": "geo database updated successfully" }
```

Env (сервер):

| Переменная | Назначение | Default |
|------------|------------|---------|
| `GEO_DB_PATH` | путь к `SxGeoCity.dat` | каталог geo установки |
| `SXGEO_CITY_URL` | zip city-базы | официальный URL Sypex |
| `SXGEO_INFO_URL` | zip TSV info | официальный URL Sypex |
| `GEO_UPDATE_DIR` | каталог хранения | каталог geo установки |

---

## 4. Hierarchy cache

Источники TSV (важно для генератора):

| Файл | Колонки (суть) |
|------|----------------|
| `country.tsv` | id, iso, continent, name_ru, name_en, … |
| `region.tsv` | id, region_iso, country_iso, name_ru, name_en, timezone |
| `city.tsv` | id, region_id, name_ru, **name_en**, lat, lng, … |

В `city.tsv` английское имя — **не** колонка русского имени (генератор берёт en-поле явно).

Артефакты на узле (логические имена):

- `SxGeoCity.dat` — IP lookup;
- hierarchy JSON — dropdown;
- `SxGeo_Info/` — TSV для пересборки;
- `update.log` — лог обновлений.

Обновление: timer (ориентир daily/monthly) или `POST /v1/admin/geo/update`. После замены `.dat` процесс Admin должен видеть новую базу (рестарт или hot-reload — по реализации узла).

---

## 5. Правила продукта

1. Только серверный Sypex — **без** внешних geo API с клиента.
2. Базу обновлять регулярно (не старше порядка месяца).
3. Кэш на клиенте TTL 24 ч.
4. Не запрашивать permission геолокации у пользователя.
5. Пустой lookup — не ошибка UX: поля пустые.
6. Не смешивать geo-prefs с полным сбросом приложения.
