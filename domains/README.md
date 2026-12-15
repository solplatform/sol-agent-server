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

The `domains/flexisip/` directory is the production domain for the Flexisip project (SIP/IM exchange node). It contains **66 markdown files** across three subdirectories:

### Three-Layer Structure

Flexisip docs use a **three-layer** architecture to avoid duplication while supporting different RAG retrieval patterns:

| Layer | File(s) | Purpose | RAG usage |
|-------|---------|---------|-----------|
| **Plan** | `00-plan.md` | List of 10 steps (no commands, ≤600 chars) | `k=1` → entire plan in one chunk |
| **Quickstart** | `quickstart/0N-*.md` | Step-by-step commands (split into ≤600 char files) | `k=16` → all steps returned |
| **Reference** | `installation.md` | Detailed reference (full configs, troubleshooting, edge cases) | Deep queries return specific sections |

### Key Sections in installation.md

- **§1–§17:** Full installation guide (MySQL, Redis, Flexisip, Coturn, Admin, Push, Conference, LIME, File-transfer, Catalog, Client, Checklist, Security)
- **§18:** Docker-рекомендация для РФ (Docker Hub, `etnperlong/flexisip:latest` — 331 MB, без Incus). Включает: доступность источников в РФ, сравнение способов, команды установки, production-чеклист.
- **§19:** TLS-сертификат (Nginx + Certbot). Домен запрашивается у пользователя, Certbot `--nginx -d <domain>`, пути к fullchain.pem + privkey.pem подставляются в `flexisip.conf` [global], transports=sips:<domain> на 5061.

**Duplication policy:** installation.md contains full configs and troubleshooting; quickstart/ files contain minimal commands with links back to installation.md sections ("подробнее — §6.1"). Commands are **not** copied from quickstart/ into installation.md — each layer serves a different purpose.

### Universal checkCommand

All `checkCommand` values in the Flexisip quickstart (10 steps) are **universal** — they check for the presence of a component by any method (package, container, systemd, process, HTTP response). If `exitCode == 0`, the step is skipped (`skipped`, "Already installed"). The installer is designed not to break existing installations (no `docker-ce` over `docker.io`, no config overwrites without backup, no duplicate users/DBs).

### RAG Optimization

`00-plan.md` contains the full list of 10 installation steps (step, title, checkCommand) in a single chunk (≤600 chars). With `k=1`, the API returns the entire plan — the LLM extracts all 10 steps from it. Includes Go, xmobile-admin build, and Geo DB Sypex steps.

Files `quickstart/0N-M-*.md` contain RAG-optimized keywords at the top ("Installation step N of 8", "Installation plan step by step") to ensure high embedding similarity for the query **"installation plan step by step"**. With `k=16`, the API returns all quickstart files in the top results.

### Chunking Strategy

Every file in `quickstart/0N-M-*.md` is **≤ 600 characters** and starts with `Шаг N` on line 1. This guarantees that **every chunk** from these files begins with the step number, enabling the LLM to sort and order installation steps correctly.

The original `01-prepare.md` … `08-catalog.md` are now **index files** with links to their split sections (e.g., `01-1a-docker-repo.md`, `01-1b-docker-install.md`, etc.).

### Quickstart Files

| Шаг | Index | Split files | Описание |
|-----|-------|-------------|----------|
| 1 | `01-prepare.md` | `01-1a-docker-repo.md`, `01-1b-docker-install.md`, `01-1c-docker-note.md`, `01-1d-docker-repo-add.md`, `01-2-go.md`, `01-3-check.md`, `01-4-checkcommand.md` | Подготовка сервера (Docker, Go, проверка) |
| 2 | `02-mysql.md` | `02-1a-install-mysql.md`, `02-1b-install-mariadb.md`, `02-1c-install-check.md`, `02-2-createdb.md`, `02-3a-createusers-create.md`, `02-3b-createusers-grant.md`, `02-4a-createtables-accounts1.md`, `02-4b-createtables-accounts2.md`, `02-4c-createtables-sessions.md`, `02-5-check.md`, `02-6-checkcommand.md` | Установка MySQL/MariaDB + БД, пользователи, таблицы |
| 3 | `03-redis.md` | `03-1-run.md`, `03-2-check.md`, `03-3-checkcommand.md` | Redis как registrar |
| 4 | `04-flexisip.md` | `04-1a-config-auth.md`, `04-1b-config-registrar.md`, `04-1c-config-router-media.md`, `04-2-run.md`, `04-3a-check.md`, `04-3b-check-note.md`, `04-4-checkcommand.md` | Flexisip proxy |
| 5 | `05-coturn.md` | `05-1-install.md`, `05-2-config.md`, `05-3-run.md`, `05-4a-check.md`, `05-4b-check-note.md`, `05-5-checkcommand.md` | Coturn STUN/TURN |
| 6 | `06-xmobile-admin.md` | `06-1-build.md`, `06-2-config.md`, `06-3-systemd.md`, `06-4-check.md`, `06-5-checkcommand.md` | Admin-сервер |
| 7 | `07-push.md` | `07-1-getkey.md`, `07-2-config.md`, `07-3-check.md`, `07-4-checkcommand.md` | Push (FCM) |
| 8 | `08-catalog.md` | `08-1-dns.md`, `08-2-ports.md`, `08-3-checklist.md`, `08-4-next.md`, `08-5-checkcommand.md` | Каталог DNS + проверка портов |

```
domains/flexisip/
├── installation.md              # Full installation guide
├── quickstart.md                # Quick start — оглавление со ссылками на 8 шагов
├── quickstart/                  # Index files + split sections (≤600 chars, each starts with "Шаг N")
│   ├── 01-prepare.md            # Index → 01-1a-*, 01-2-*, ...
│   ├── 01-1a-docker-repo.md     # Шаг 1: Docker (репозиторий)
│   ├── 01-1b-docker-install.md  # Шаг 1: Docker (установка)
│   ├── 01-1c-docker-note.md     # Шаг 1: Docker (рекомендации)
│   ├── 01-1d-docker-repo-add.md # Шаг 1: Docker (репозиторий, добавление)
│   ├── 01-2-go.md               # Шаг 1: Go
│   ├── 01-3-check.md            # Шаг 1: Проверка
│   ├── 01-4-checkcommand.md     # Шаг 1: checkCommand
│   ├── 02-mysql.md              # Index → 02-1a-*, 02-2-*, ...
│   ├── 02-1a-install-mysql.md   # Шаг 2: Установка MySQL
│   ├── 02-1b-install-mariadb.md # Шаг 2: Установка MariaDB
│   ├── 02-1c-install-check.md   # Шаг 2: Проверка установки
│   ├── 02-2-createdb.md         # Шаг 2: Создание базы
│   ├── 02-3a-createusers-create.md  # Шаг 2: CREATE USER
│   ├── 02-3b-createusers-grant.md   # Шаг 2: GRANT
│   ├── 02-4a-createtables-accounts1.md  # Шаг 2: tables (accounts, ч.1)
│   ├── 02-4b-createtables-accounts2.md  # Шаг 2: tables (accounts, ч.2)
│   ├── 02-4c-createtables-sessions.md   # Шаг 2: tables (admin_sessions)
│   ├── 02-5-check.md            # Шаг 2: Проверка
│   ├── 02-6-checkcommand.md     # Шаг 2: checkCommand
│   ├── 03-redis.md              # Index → 03-1-*, 03-2-*, ...
│   ├── 03-1-run.md              # Шаг 3: Запуск контейнера
│   ├── 03-2-check.md            # Шаг 3: Проверка
│   ├── 03-3-checkcommand.md     # Шаг 3: checkCommand
│   ├── 04-flexisip.md           # Index → 04-1a-*, 04-2-*, ...
│   ├── 04-1a-config-auth.md     # Шаг 4: Конфигурация (Auth)
│   ├── 04-1b-config-registrar.md # Шаг 4: Конфигурация (Registrar)
│   ├── 04-1c-config-router-media.md # Шаг 4: Конфигурация (Router + MediaRelay)
│   ├── 04-2-run.md              # Шаг 4: Запуск контейнера
│   ├── 04-3a-check.md           # Шаг 4: Проверка
│   ├── 04-3b-check-note.md      # Шаг 4: Проверка (рекомендации)
│   ├── 04-4-checkcommand.md     # Шаг 4: checkCommand
│   ├── 05-coturn.md             # Index → 05-1-*, 05-2-*, ...
│   ├── 05-1-install.md          # Шаг 5: Установка
│   ├── 05-2-config.md           # Шаг 5: Конфигурация
│   ├── 05-3-run.md              # Шаг 5: Запуск
│   ├── 05-4a-check.md           # Шаг 5: Проверка
│   ├── 05-4b-check-note.md      # Шаг 5: Проверка (рекомендации)
│   ├── 05-5-checkcommand.md     # Шаг 5: checkCommand
│   ├── 06-xmobile-admin.md      # Index → 06-1-*, 06-2-*, ...
│   ├── 06-1-build.md            # Шаг 6: Сборка
│   ├── 06-2-config.md           # Шаг 6: Конфигурация
│   ├── 06-3-systemd.md          # Шаг 6: Systemd unit
│   ├── 06-4-check.md            # Шаг 6: Проверка
│   ├── 06-5-checkcommand.md     # Шаг 6: checkCommand
│   ├── 07-push.md               # Index → 07-1-*, 07-2-*, ...
│   ├── 07-1-getkey.md           # Шаг 7: Получение ключа
│   ├── 07-2-config.md           # Шаг 7: Настройка Flexisip
│   ├── 07-3-check.md            # Шаг 7: Проверка
│   ├── 07-4-checkcommand.md     # Шаг 7: checkCommand
│   ├── 08-catalog.md            # Index → 08-1-*, 08-2-*, ...
│   ├── 08-1-dns.md              # Шаг 8: Каталог DNS
│   ├── 08-2-ports.md            # Шаг 8: Проверка портов
│   ├── 08-3-checklist.md        # Шаг 8: Полный чеклист
│   ├── 08-4-next.md             # Шаг 8: Дальше
│   └── 08-5-checkcommand.md     # Шаг 8: checkCommand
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
