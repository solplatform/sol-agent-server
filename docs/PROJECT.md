# SolAgent — Архитектура проекта

## Обзор

SolAgent — RAG-агент с поддержкой мульти-LLM (OpenAI, GigaChat, DeepSeek, Grok) и локальных баз знаний по доменам.

**Стек:**
- **Клиент:** Flutter (Dart) — Linux, Android, iOS, Web
- **Сервер:** Python 3.12 + FastAPI — RAG, ChromaDB
- **SSH:** dartssh2 — терминал и управление серверами

---

## Архитектура окружений

| Окружение | Домен | Порт | Где запущено | Назначение |
|-----------|-------|------|-------------|------------|
| **Dev** | `dev.solplatform.pro` | → `<dev-lan-ip>:8000` | Локальная машина | Разработка |
| **Prod** | `api.solplatform.pro` | → `127.0.0.1:8002` | Сервер (`<prod-server>`) | Продакшен |

### Сетевая схема

```
┌─────────────────────────────────────────────────────────┐
│  Интернет                                                  │
└────────────┬───────────────────────────┬────────────────┘
             │                           │
     dev.solplatform.pro          api.solplatform.pro
     (SSL: Lets Encrypt)          (SSL: Lets Encrypt)
              │                           │
              ▼                           ▼
┌─────────────────────────┐  ┌──────────────────────────────┐
│  Nginx на сервере        │  │  Nginx на сервере             │
│  :443 → <dev-lan-ip>:8000│  │  :443 → 127.0.0.1:8002       │
└────────────┬────────────┘  └────────────┬─────────────────┘
              │                             │
              ▼                             ▼
┌─────────────────────────────────────────┐  ┌──────────────────────────────┐
│  Локальная машина                        │  │  Сервер (<prod-server>)       │
│  uvicorn :8000 (systemd, без --reload)   │  │  <deploy-path>/sol-agent-server/ │
│  start-dev.sh: uvicorn :8000, без --reload│  │  uvicorn 127.0.0.1:8002       │
│                                          │  │  (start-prod.sh)              │
└─────────────────────────────────────────┘  └──────────────────────────────┘
```

---

## Архитектура сервера (Тонкий сервер)

Сервер — **только RAG retrieval**. Никаких LLM-вызовов, SSH или tools на бэкенде.

```
app/
├── main.py              # FastAPI app, CORS, lifespan
├── config.py            # pydantic-settings (.env)
├── core/
│   ├── logging.py       # Единый logger `solagent`: console + RotatingFileHandler (logs/app.log)
│   └── security.py      # Зарезервировано под auth (сейчас пусто; аутентификации нет)
├── api/routes/
│   ├── health.py        # GET /api/health
│   ├── domains.py       # GET /api/domains
│   └── chat.py          # POST /api/chat — RAG retrieval only (sync, threadpool)
├── domains/manager.py   # Список/проверка доменов (игнорирует `_`/`.`)
├── models/schemas.py    # Pydantic схемы (k: 1..50, question ≤4000)
├── rag/engine.py        # RAG: split -> embed (singleton) -> ChromaDB -> search
└── __init__.py          # pysqlite3 monkey-patch (если установлен)
```

### API Endpoints

**Health Check**
```
GET /api/health
→ {"status": "ok"}
```

**RAG Chat**
```
POST /api/chat
Body: {"domain": "flexisip", "question": "...", "k": 4}
  domain: 1..64 символов; question: 1..4000; k: 1..50 (по умолчанию 4)
→ {"domain": "flexisip", "chunks": [{"text", "source", "score"}]}
```
Ошибки: 404 — домен не найден; 500 — внутренняя ошибка RAG (детали только в `logs/app.log`,
клиенту возвращается `Internal RAG error (see server logs)`).

**Domains**
```
GET /api/domains
→ {"domains": ["flexisip"]}
```

---

## RAG Pipeline

```
Документы (.md, .txt, .pdf)
    │
    ▼
[Парсер] native UTF-8 (.md/.txt) + pypdf (.pdf; ошибки парсинга → warning, файл пропускается)
    │
    ▼
[Сплиттер] RecursiveCharacterTextSplitter
    chunk_size=600, overlap=150
    │
    ▼
[Эмбеддинги] BAAI/bge-m3 (singleton на процесс, normalize_embeddings=True)
    │
    ▼
[ChromaDB] persist → domains/{name}/chroma_db/ (collection "langchain", cosine)
    переиндексация атомарная: chroma_db.tmp/ → swap → chroma_db/
    │
    ▼
[Поиск] fresh Chroma из диска → similarity_search_with_relevance_scores
    k = min(k, число чанков); опционально RAG_MIN_SCORE
    │
    ▼
[Ответ] chunks → клиент генерирует ответ через LLM
```

- Игнорируются каталоги/файлы, начинающиеся с `_` или `.`, а также `chroma_db/` и `logs/`.
- Один `RAGEngine` на процесс; `search()` открывает свежий `Chroma` из диска и сбрасывает
  внутренний кэш ChromaDB (`SharedSystemClient.clear_system_cache()`) при изменении
  `chroma.sqlite3` (mtime/size/inode) — переиндексация без рестарта не даёт ни
  «Collection does not exist», ни «Missing metadata segment».
- Эндпоинт `/api/chat` синхронный: FastAPI выполняет его в threadpool (encode/search не блокирует event loop).
- **Step-expansion для установщика:** если question содержит `commands`/`команд` и `step N`/`шаг N`,
  возвращаются ВСЕ split-файлы `quickstart/NN-<digit>*.md` (кроме `*checkcommand*`) в порядке
  имён файлов — клиентский `k=4` недостаточен для шагов из 5–11 файлов. Отключается
  `RAG_STEP_EXPANSION=false`.
- **Детерминированные маршруты** (`_fixed_sources`, файл возвращается целиком, в порядке `chunk_index`,
  без отсечения по score): `diagnostics`/`troubleshoot`/`не работает` → `00-diagnostics.md`;
  `research`/аудит → `00-research.md`; `installation plan`/`план установки` → `00-plan.md`;
  `about`/`overview` (+ `lang=xx` → `00-about.xx.md`) → `00-about.md`;
  `client app`/приглашение → `quickstart/08-6-client-app.md`; проверка сервера → `quickstart/08-7-server-check.md`.
  Отдельный маршрут для входа/пароля `admin` (`ADMIN_LOGIN_QUERY_RE`, проверяется раньше `diagnostics`):
  возвращает `00-diagnostics.md` + `quickstart/06-3b-admin-user.md` (проверка строки `accounts`
  и SQL-upsert пароля).

---

## Структура домена

> Full guide: [domains/README.md](../domains/README.md)

```
domains/{name}/
├── 00-plan.md           # План установщика: N шагов + checkCommand (любой размер: все чанки возвращаются по порядку)
├── quickstart.md        # Человекочитаемый индекс шагов (ссылки)
├── quickstart/          # RAG-ориентированные файлы: каждый ≤600 chars, первая строка «Шаг N…»
│   ├── 01-prepare.md … 08-verify.md   # index-файлы шагов
│   └── 01-1a-*.md, 04-1e-*.md, 06-1-geo.md, ...
├── installation.md      # Reference (§1–§19): полные конфиги, troubleshooting
├── documents/           # Загруженные файлы (.md, .txt, .pdf; любая вложенность)
├── chroma_db/           # Векторная БД ChromaDB (ignored)
├── logs/                # Логи индексации (ignored)
└── README.md            # Описание домена (опционально)
```

Трёхслойная структура (plan / quickstart / reference), RAG-контракт (quickstart ≤600 символов; 00-*.md без лимита,
`Шаг N` в первой строке) и валидатор `scripts/check_domain_docs.py` описаны в
[domains/README.md](../domains/README.md).

---

## Конфигурация (.env)

| Переменная | По умолчанию | Назначение |
|------------|--------------|------------|
| `APP_NAME` | `SolAgent` | Заголовок FastAPI |
| `DEBUG` | `false` | FastAPI debug (на проде держать `false`) |
| `HOST` / `PORT` | `0.0.0.0` / `8000` | Информационно (фактические задаются в `uvicorn`) |
| `RAG_MIN_SCORE` | `0.0` | Минимальный relevance score чанков (0 = без отсечения); для cosine score ∈ [-1, 1] |
| `RAG_STEP_EXPANSION` | `true` | Для запросов `commands for step N` возвращать все split-файлы шага N (k игнорируется) |

LLM-переменных в `.env` нет: сервер retrieval-only, LLM вызывается на клиенте.

---

## Индексация доменов

```bash
# Один домен (сервис должен быть доступен для post-index проверки)
python scripts/index_domain.py --domain flexisip

# Все домены
python scripts/index_domain.py --all

# API на другом порту/хосте (prod: 127.0.0.1:8002)
python scripts/index_domain.py --domain flexisip --api-url http://127.0.0.1:8002

# Офлайн-индексация без health check и пост-проверки
python scripts/index_domain.py --domain flexisip --skip-verify

# Dry-run (только показать, без записи; модель эмбеддингов не загружается)
python scripts/index_domain.py --domain flexisip --dry-run
```

- URL API по умолчанию: env `SOLAGENT_API_URL` или `http://127.0.0.1:8000`.
- Переиндексация атомарная: сборка в `chroma_db.tmp/` → swap → удаление старого `chroma_db/`
  (при ошибке старый индекс остаётся).
- Если сервис недоступен (и не передан `--skip-verify`) — домен помечается FAILED, exit code 1.
- Перед индексацией полезно прогнать `python scripts/check_domain_docs.py` (валидатор docs/RAG-контракта).

---

## Клиент (Flutter)

### Backend URL

| Режим | URL | Где |
|-------|-----|-----|
| Debug | `https://dev.solplatform.pro` | Nginx → локальная машина:8000 |
| Release | `https://api.solplatform.pro` | Nginx → сервер:8002 |

### SSH-модуль (Фаза 3)
- Генерация ключей (RSA/ED25519)
- Хранение в secure storage
- Bootstrap на сервере
- Терминал (xterm + dartssh2)

### Tools и HITL (Фаза 4)
- `read_file` — безопасный
- `write_file` — опасный (HITL)
- `systemctl_status` — безопасный
- `systemctl_restart` — опасный (HITL)
- `get_logs` — безопасный
- `check_ports` — безопасный
- `validate_config` — безопасный

---

## Запуск

### Сервер (локально)
```bash
cd sol-agent-server
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
./start-dev.sh
# или вручную: uvicorn app.main:app --host 0.0.0.0 --port 8000
```
> **Важно:** не используйте `--reload`: рестарты сбрасывают прогретую модель эмбеддингов
> (bge-m3 ~2+ GB) и рвут запросы. `start-dev.sh` запускает uvicorn без `--reload`.

### Сервер (продакшен на сервере)
```bash
cd /path/to/sol-agent-server
./start-prod.sh
# или вручную: .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8002
```
Nginx проксирует `api.solplatform.pro:443 → 127.0.0.1:8002`.

### Клиент
```bash
cd sol-agent
flutter run -d linux      # Debug
flutter run -d linux --release  # Release
```

### Nginx (обновить после изменений)
```bash
sudo nginx -t && sudo systemctl reload nginx
```

---

## Статус фаз

| Фаза | Описание | Статус |
|------|----------|--------|
| 1 | Мульти-доменная архитектура | ✅ Закрыта |
| 2 | Первый домен Flexisip (RAG) | ✅ Закрыта |
| 3 | SSH-клиент и tools во Flutter (RSA/ED25519, терминал, bootstrap) | ✅ Закрыта |
| 4 | Агент на фронте (function-calling, RAG tool, loop breaker, история) | ✅ Закрыта |
| 5 | Админ-часть (обучение) | ⏸ Отложена (не нужна для open-source, документация вместо неё) |
| 6 | Flutter-приложение (улучшение UX: настройки, домены, LLM-профили, useRetrieval, dropdown домена, очистка) | ✅ Закрыта |
| 7 | Универсальность (docs/README доменов, docs/TOOLS.md, docs/LOGGING.md) | ✅ Закрыта |

---

## Известные проблемы и решения

> Историческая диагностика (2026-12-13) — в [DEV_TROUBLESHOOTING.md](DEV_TROUBLESHOOTING.md).

### Периодические 500 ChromaDB (collection_name mismatch)

**Статус:** Решено.

**Проблема (исторически):** `Chroma.from_documents()` создавал коллекцию с именем по умолчанию `"default"`, а поиск искал `"langchain"` → после рестарта первый запрос давал 500.

**Решение (актуальное состояние кода):**
- `collection_name="langchain"` используется единообразно при создании/открытии коллекции (`app/rag/engine.py`).
- `search()` всегда открывает свежий `Chroma(...)` из диска — in-memory кэш Chroma упразднён,
  поэтому переиндексация без рестарта не даёт `Collection does not exist`.
- Переиндексация: `python scripts/index_domain.py --domain flexisip [--api-url URL | --skip-verify]`.
- `--reload` из `start-dev.sh` убран: рестарты лишние (сбрасывают прогретую модель и рвут запросы).

### Stale collection после переиндексации (без перезапуска)

**Статус:** Решено. `search()` не использует кэш Chroma: при каждом поиске создаётся свежий инстанс из `chroma_db/`.
Переиндексация атомарная (`chroma_db.tmp/` → swap), так что поиск либо видит старый индекс, либо уже новый.

**Тест без перезапуска Uvicorn:**
```bash
python scripts/index_domain.py --domain flexisip
curl -s -X POST http://127.0.0.1:8000/api/chat \
  -H 'Content-Type: application/json' \
  -d '{"domain":"flexisip","question":"test","k":1}'
# → 200 OK (не 500)
```

### Полная проверка при переиндексации

**Статус:** Решено (доработано).

Скрипт `scripts/index_domain.py`:
1. **Pre-index health check** — `GET <api-url>/api/health` (3 попытки, задержка 2с).
2. **Индексация** — `reindex_domain()` (атомарно, сборка в `chroma_db.tmp/`).
3. **Post-index verification** — `POST <api-url>/api/chat` (200 + непустые chunks).

`--api-url` (или env `SOLAGENT_API_URL`) задаёт адрес API (prod: `http://127.0.0.1:8002`).
Если сервис недоступен — домен помечается FAILED, exit code 1; для офлайн-индексации
используйте `--skip-verify`.

### Цикл рестартов uvicorn (`address already in use`)

**Статус:** Решено (процедура).

**Симптом:** в `logs/app.log` каждые ~6 секунд пары `Запуск SolAgent` / `Остановка приложения`;
`systemctl status solagent` (prod) или `systemctl --user status sol-agent.service` (dev) —
`activating (auto-restart)`, счётчик рестартов растёт тысячами; в journal —
`[Errno 98] error while attempting to bind on address ... address already in use`.

**Причина:** порт (dev `:8000`, prod `:8002`) уже занят «осиротевшим»/ручным `uvicorn`
(`./start-dev.sh`, `nohup uvicorn ...`), запущенным вне systemd, а юнит с `Restart=always`
бесконечно пытается занять тот же порт. Живой процесс при этом отдаёт **старый код из памяти**
(uvicorn не перечитывает Python на ходу) — новая БД + старый regex движка.

**Проверка/фикс:**
```bash
ss -tlnp | grep -E ':8000|:8002'                  # кто держит порт
systemctl --user status sol-agent.service         # dev: цикл рестартов?
ps -o pid,lstart,cmd -p <pid>                     # «осиротевший» процесс
kill <pid>                                        # systemd сразу займёт порт свежим кодом
systemctl --user is-active sol-agent.service && curl -s http://127.0.0.1:8000/api/health
```

**Правило:** dev-бэкенд (`:8000`) живёт под user-юнитом `sol-agent.service`
(`~/.config/systemd/user/sol-agent.service`), prod (`:8002`) — под systemd-юнитом
`solagent.service` на сервере. Не запускать второй `uvicorn` на тот же порт; после правок
`app/`/`engine.py` перезапускать юнит, а не плодить процессы.
