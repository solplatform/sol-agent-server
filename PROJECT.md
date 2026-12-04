# SolAgent

Python-проект на **FastAPI** для работы с доменами (базами знаний) через RAG-архитектуру.

## Окружения

| Окружение | Порт | Описание |
|-----------|------|----------|
| Dev | 8000 | `~/Projects/SolAgent`, `--reload` |
| Prod | 8001 | `~/Projects/SolAgent-prod`, production |

## API Endpoints

- `GET /api/health` — health check
- `GET /api/domains` — список доменов
- `POST /api/chat` — чат с RAG (body: message, domain, api_key, model, base_url)
- `POST /api/domains/{name}/upload` — удалён. Обучение базы знаний: через сервер, CLI-скрипт scripts/index_domain.py (добавляется в Фазе 1). Upload через API отключён.

## Архитектура

```
app/
├── main.py              # FastAPI app, роуты, middleware
├── config.py            # pydantic-settings (.env)
├── core/
│   ├── logging.py       # Console + RotatingFileHandler
│   └── security.py      # X-API-Key verification
├── api/routes/
│   ├── health.py        # GET /api/health
│   ├── domains.py       # GET /api/domains
│   └── chat.py          # POST /api/chat — RAG + LLM
├── domains/manager.py   # Список/проверка доменов
├── models/schemas.py    # Pydantic схемы
├── rag/engine.py        # RAG: split -> embed -> ChromaDB -> search
└── llm/client.py        # OpenAI-compatible API wrapper
```

## RAG Pipeline

1. Сбор документов: рекурсивный обход `domains/{name}/` и `documents/`
2. Парсинг: `.md` -> текст, `.pdf` -> pypdf
3. Сплиттинг: RecursiveCharacterTextSplitter (chunk=800, overlap=150)
4. Эмбеддинги: all-MiniLM-L6-v2
5. ChromaDB: persist в `domains/{name}/chroma_db/`
6. Поиск: similarity_search_with_relevance_scores(k=4)
7. LLM: system prompt + контекст + question, temperature=0.3

## Настройки (.env)

| Переменная | Default | Описание |
|------------|---------|----------|
| APP_NAME | SolAgent | Название |
| DEBUG | True | Dev mode |
| HOST | 0.0.0.0 | Bind host |
| PORT | 8000 | Bind port |

## Структура домена

```
domains/{name}/
├── documents/     # Загруженные файлы
├── chroma_db/     # Векторная БД
└── README.md      # Описание
```

## Обучение базы знаний (ingestion)

Обучение базы знаний: через сервер, CLI-скрипт `scripts/index_domain.py`.
Upload через API отключён.

```bash
# Один домен
python scripts/index_domain.py --domain flexisip

# Все домены
python scripts/index_domain.py --all

# Dry-run (только показать, без записи)
python scripts/index_domain.py --domain flexisip --dry-run
```

После индексации перезапустите uvicorn, чтобы работающий процесс подхватил
новую БД (in-memory кэш RAGEngine).

## Запуск

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
