# Domains — Domain Knowledge Bases

## Overview

A **domain** is a folder under `domains/` that contains documents for a specific topic. Documents are indexed into a vector database (ChromaDB) and made available for RAG (Retrieval-Augmented Generation) queries via the `/api/chat` endpoint.

Each domain is fully isolated — its vector store, logs, and documents live inside its own folder.

## Structure

```
domains/<name>/
├── documents/           # Document files (subfolders supported, any depth)
│   ├── subdir/
│   │   └── guide.md
│   └── manual.pdf
├── chroma_db/           # Vector database (auto-generated, not committed)
├── logs/                # Ingestion logs (auto-generated, not committed)
└── *.md                 # Optional top-level documents (e.g., README.md)
```

**Key points:**

- `documents/` is the recommended folder for your knowledge base files, but **any** `.md` or `.pdf` file anywhere inside the domain folder is picked up recursively.
- Subfolders can be nested to any depth.
- Directories starting with `_` are ignored.

**Supported file types:**

| Type | Extension | Parser |
|------|-----------|--------|
| Markdown | `.md`, `.txt` | Native UTF-8 reader |
| PDF | `.pdf` | `pypdf` |

## Adding a Domain

Follow these steps to add a new domain:

### 1. Create the domain folder

```bash
mkdir -p domains/<name>/documents
```

### 2. Add your documents

Place `.md`, `.txt`, or `.pdf` files inside the domain folder (anywhere — top-level or nested under `documents/`):

```
domains/<name>/
├── README.md                    # Optional: domain description
└── documents/
    ├── getting-started.md
    ├── api-reference.md
    └── troubleshooting.pdf
```

### 3. Index the domain

Run the indexing script from the project root:

```bash
python scripts/index_domain.py --domain <name>
```

This will:
- Read all `.md` and `.pdf` files recursively
- Split them into chunks (600 chars, 150 overlap)
- Generate embeddings using `BAAI/bge-m3`
- Store the vector index in `domains/<name>/chroma_db/`

### 4. Verify

Test the domain via the chat API:

```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"domain":"<name>","question":"test","k":3}'
```

Expected response:

```json
{
  "domain": "<name>",
  "chunks": [
    {
      "text": "...",
      "source": "documents/getting-started.md",
      "score": 0.7234
    }
  ]
}
```

## Real Example — Flexisip

The `domains/flexisip/` directory is the production domain for the Flexisip project (SIP/IM exchange node). It contains **18 markdown files** across three subdirectories:

### Universal checkCommand

All `checkCommand` values in the Flexisip quickstart (8 steps) are **universal** — they check for the presence of a component by any method (package, container, systemd, process, HTTP response). If `exitCode == 0`, the step is skipped (`skipped`, "Already installed"). The installer is designed not to break existing installations (no `docker-ce` over `docker.io`, no config overwrites without backup, no duplicate users/DBs).

### RAG Optimization

Files `quickstart/01-prepare.md` through `quickstart/08-catalog.md` contain RAG-optimized keywords at the top ("Installation step N of 8", "Installation plan step by step") to ensure high embedding similarity for the query **"installation plan step by step"**. With `k=16`, the API returns all 8 quickstart files in the top results.

### Quickstart Files

| Файл | Описание |
|------|----------|
| `01-prepare.md` | Подготовка сервера (Docker, Nginx, PHP-FPM, Go, Redis, Git) |
| `02-mysql.md` | Установка MySQL/MariaDB + создание БД `xmobile_sip`, пользователей и таблиц |
| `03-redis.md` | Redis как registrar для Flexisip |
| `04-flexisip.md` | Конфигурация и запуск Flexisip proxy |
| `05-coturn.md` | Coturn STUN/TURN сервер |
| `06-xmobile-admin.md` | Сборка и запуск Admin-сервера |
| `07-push.md` | Push-уведомления (FCM) |
| `08-catalog.md` | Каталог DNS и проверка портов |

```
domains/flexisip/
├── installation.md              # Full installation guide
├── quickstart.md                # Quick start — оглавление со ссылками на 8 шагов
├── quickstart/                  # 8 отдельных файлов по одному на шаг (для RAG)
│   ├── 01-prepare.md
│   ├── 02-mysql.md
│   ├── 03-redis.md
│   ├── 04-flexisip.md
│   ├── 05-coturn.md
│   ├── 06-xmobile-admin.md
│   ├── 07-push.md
│   └── 08-catalog.md
├── documents/
│   ├── xmobile-admin/
│   │   ├── ADMIN_API.md
│   │   ├── ADMIN_GEO.md
│   │   ├── ADMIN_MODEL.md
│   │   └── ADMIN_OPS.md
│   ├── xmobile-android/
│   │   ├── ANDROID.md
│   │   ├── ANTISPAM_CLIENT.md
│   │   ├── CALL_TRANSFER.md
│   │   ├── CATALOG_BACKUP.md
│   │   ├── CATALOG_TLS_CA.md
│   │   ├── CHAT_SDK_PIN_ALPHA_64.md
│   │   ├── CONTACTS_EDITOR_AND_SOURCES.md
│   │   ├── FILE_TRANSFER_CATALOG.md
│   │   ├── LOCAL_SDK.md
│   │   ├── NO_HACKS.md
│   │   └── SDK_PATCH_ICE_CRASH.md
│   └── xmobile-flexisip/
│       └── FLEXISIP_KB.md
├── chroma_db/                   # Generated (not committed)
└── logs/                        # Generated (not committed)
```

See `domains/flexisip/` for a real-world reference on how to organize documents across multiple subtopics.

## Embedding Model

All domains use the same embedding model, configured in `app/rag/engine.py`:

- **Model:** `BAAI/bge-m3`
- **Type:** Multilingual sentence transformer
- **Languages:** Supports both English and Russian (and 100+ other languages)
- **Framework:** LangChain `SentenceTransformerEmbeddings`

No per-domain configuration is needed — the model is shared across all domains.

## What NOT to Commit

The following files are **auto-generated** and listed in `.gitignore`:

| Path | Description |
|------|-------------|
| `domains/*/chroma_db/` | Binary ChromaDB vector index |
| `domains/*/logs/ingest.log` | Ingestion log (rotating, 5MB × 3 backups) |

Do **not** commit these files. Only document files (`.md`, `.txt`, `.pdf`) should be tracked in git.

## Reindexing

To update an existing domain (e.g., after adding or modifying documents):

```bash
# Reindex a single domain (deletes old chroma_db and rebuilds)
python scripts/index_domain.py --domain <name>

# Reindex all domains at once
python scripts/index_domain.py --all

# Preview what would be indexed (no DB write)
python scripts/index_domain.py --domain <name> --dry-run
```

Reindexing is safe — the old vector store is deleted before the new one is created.
