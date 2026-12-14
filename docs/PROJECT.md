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
| **Dev** | `dev.solplatform.pro` | → `PLACEHOLDER_DEV_LAN_IP:8000` | Локальная машина | Разработка |
| **Prod** | `api.solplatform.pro` | → `127.0.0.1:8002` | Сервер (`sol-agent-server`) | Продакшен |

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
│  :443 → PLACEHOLDER_DEV_LAN_IP:8000│  │  :443 → 127.0.0.1:8002       │
└────────────┬────────────┘  └────────────┬─────────────────┘
             │                             │
             ▼                             ▼
┌─────────────────────────────────────────┐  ┌──────────────────────────────┐
│  Локальная машина                        │  │  Сервер (PLACEHOLDER_PROD_SERVER)       │
│  uvicorn :8000 (systemd, без --reload)   │  │  PLACEHOLDER_DEPLOY_PATH/Projects/       │
│  start-dev.sh содержит --reload          │  │  sol-agent-server/            │
│  (для ручного запуска — не использовать  │  │  uvicorn :8002                │
│   в проде)                               │  │                              │
└─────────────────────────────────────────┘  └──────────────────────────────┘
```

---

## Архитектура сервера (Тонкий сервер)

Сервер — **только RAG retrieval**. Никаких LLM-вызовов, SSH или tools на бэкенде.

```
app/
├── main.py              # FastAPI app, CORS, middleware
├── config.py            # pydantic-settings (.env)
├── core/
│   ├── logging.py       # Console + RotatingFileHandler
│   └── security.py      # X-API-Key verification
├── api/routes/
│   ├── health.py        # GET /api/health
│   ├── domains.py       # GET /api/domains
│   └── chat.py          # POST /api/chat — RAG retrieval only
├── domains/manager.py   # Список/проверка доменов
├── models/schemas.py    # Pydantic схемы
├── rag/engine.py        # RAG: split -> embed -> ChromaDB -> search
└── __init__.py          # pysqlite3 monkey-patch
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
→ {"domain": "flexisip", "chunks": [{"text", "source", "score"}]}
```

**Domains**
```
GET /api/domains
→ {"domains": ["flexisip"]}
```

---

## RAG Pipeline

```
Документы (.md, .pdf)
    │
    ▼
[Парсер] unstructured + pypdf
    │
    ▼
[Сплиттер] RecursiveCharacterTextSplitter
    chunk_size=600, overlap=150
    │
    ▼
[Эмбеддинги] BAAI/bge-m3
    │
    ▼
[ChromaDB] persist → domains/{name}/chroma_db/
    │
    ▼
[Поиск] similarity_search_with_relevance_scores(k=4)
    │
    ▼
[Ответ] chunks → клиент генерирует ответ через LLM
```

---

## Структура домена

> Full guide: [domains/README.md](../domains/README.md)

```
domains/{name}/
├── documents/     # Загруженные файлы (.md, .pdf)
├── chroma_db/     # Векторная БД ChromaDB
├── logs/          # Логи индексации
└── README.md      # Описание домена
```

---

## Индексация доменов

```bash
# Один домен
python scripts/index_domain.py --domain flexisip

# Все домены
python scripts/index_domain.py --all

# Dry-run (только показать, без записи)
python scripts/index_domain.py --domain flexisip --dry-run
```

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
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
> **Важно:** `--reload` — для ручной разработки. В systemd/dev-сервисе запуск **без** `--reload`, чтобы не было частых рестартов и 500 ChromaDB (см. [DEV_TROUBLESHOOTING.md](DEV_TROUBLESHOOTING.md)).

### Сервер (продакшен на сервере)
```bash
cd PLACEHOLDER_DEPLOY_PATH/Projects/sol-agent-server
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8002
```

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

### Периодические 500 ChromaDB (collection_name mismatch)

**Статус:** Решено (см. [DEV_TROUBLESHOOTING.md](DEV_TROUBLESHOOTING.md))

**Проблема:** `Chroma.from_documents()` создавал коллекцию с именем по умолчанию `"default"`, а `load_domain_existing()` искал `"langchain"`. После каждого перезапуска процесса первый запрос шёл через `load_domain_existing()` → коллекция не найдена → **500**.

**Решение:**
- В `app/rag/engine.py` добавлен `collection_name="langchain"` во всех 3 местах: `load_domain()`, `reindex_domain()`, `load_domain_existing()` (уже был)
- **`search()` больше не использует `_db_cache`** — каждый запрос создаёт свежий `Chroma(...)` прямо из диска. Это предотвращает stale collection reference после переиндексации (новый UUID на диске, старый UUID в кэше → 500)
- Переиндексация: `python scripts/index_domain.py --domain flexisip`
- После рестарта — **200 OK** на первый запрос

**Причина периодичности:** кэш `_db_cache` in-memory — работает пока процесс жив. При каждом рестарте (systemd restart) кэш сбрасывается. При запуске с `--reload` (start-dev.sh) — частые рестарты → частые 500.

### Stale collection после переиндексации (без перезапуска)

**Статус:** Решено (фикс в `search()`, строки 148-174 engine.py)

**Проблема:** После `reindex_domain()` на диске создаётся новая коллекция ChromaDB с новым UUID. Uvicorn-процесс держит в `_db_cache` старую ссылку на Chroma с мёртвым UUID. Следующий запрос к `/api/chat` → **500 "Collection does not exist"**.

**Решение:** `search()` в `app/rag/engine.py` больше не доверяет `_db_cache`. При `db_path.exists()` — создаётся новый `Chroma(...)` из диска перед каждым поиском. Кэш `_db_cache` используется только для `load_domain()` (первичное создание), но не для `search()`.

**Тест без перезапуска Uvicorn:**
```bash
# Переиндексировать
python scripts/index_domain.py --domain flexisip
# Проверить (без рестарта uvicorn)
curl -s -X POST http://127.0.0.1:8000/api/chat \
  -d '{"domain":"flexisip","question":"test","k":1}'
→ 200 OK (не 500)
```

### Полная проверка при переиндексации

**Статус:** Решено (фикс в `scripts/index_domain.py`)

Скрипт `index_domain.py` теперь выполняет полную проверку:

1. **Pre-index health check** — проверяет `/api/health` (3 попытки, задержка 2с)
2. **Реальная индексация** — `reindex_domain()`
3. **Post-index verification** — тестовый запрос к `/api/chat` с проверкой 200 + непустые chunks

Если post-index проверка падает — домен помечается как FAILED, скрипт возвращает exit code 1.
