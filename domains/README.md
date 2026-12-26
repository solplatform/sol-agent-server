# Domains — Domain Knowledge Bases

## Overview

A **domain** is a folder under `domains/` that contains documents for a specific topic. Documents are indexed into a vector database (ChromaDB) and made available for RAG (Retrieval-Augmented Generation) queries via the `/api/chat` endpoint.

Each domain is fully isolated — its vector store, logs, and documents live inside its own folder.

## Structure

```
domains/<name>/
├── 00-plan.md           # Installer plan: N steps + checkCommand (any size: all chunks returned in order)
├── quickstart.md        # Human-readable step index (links)
├── quickstart/          # RAG-oriented split files: every file ≤600 chars, line 1 = "Шаг N..."
│   ├── 01-prepare.md    # Step index files (01-…, 02-…, …, 08-…)
│   └── 01-1a-*.md ...   # Split command files (Docker, MySQL, TLS, Geo, …)
├── installation.md      # Reference: full configs, troubleshooting, edge cases (§1–§19)
├── documents/           # Knowledge-base documents (any depth)
│   ├── subdir/
│   │   └── guide.md
│   └── manual.pdf
├── chroma_db/           # Vector database (auto-generated, not committed)
├── logs/                # Ingestion logs (auto-generated, not committed)
└── *.md                 # Optional top-level documents (e.g. README.md)
```

**Key points:**

- **Any** `.md`, `.txt` or `.pdf` file inside the domain folder is picked up recursively.
- Subfolders can be nested to any depth.
- Folders/files starting with `_` or `.` are skipped; `chroma_db/` and `logs/` are skipped.
- Domain names starting with `_` or `.` are not listed in `/api/domains` and skipped by `--all`.

**Supported file types:**

| Type | Extension | Parser |
|------|-----------|--------|
| Markdown | `.md` | Native UTF-8 reader |
| Plain text | `.txt` | Native UTF-8 reader |
| PDF | `.pdf` | `pypdf` (parse errors are logged and skipped) |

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

Run the indexing script from the project root (the API service should be running for post-index verification):

```bash
python scripts/index_domain.py --domain <name>
# If the API runs on another port (e.g. prod 8002) or host:
python scripts/index_domain.py --domain <name> --api-url http://127.0.0.1:8002
# Offline indexing (no health check / post-index verification):
python scripts/index_domain.py --domain <name> --skip-verify
```

This will:
- Read all `.md`, `.txt` and `.pdf` files recursively (skipping `_`/`.` dirs and `chroma_db/`, `logs/`)
- Split them into chunks (600 chars, 150 overlap)
- Generate embeddings using `BAAI/bge-m3` (normalized, cosine collection)
- Store the vector index in `domains/<name>/chroma_db/` (built in `chroma_db.tmp/` then swapped atomically)
- Verify the indexed domain via `POST /api/chat` (unless `--skip-verify`)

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

The `domains/flexisip/` directory is the production domain for the Flexisip project (SIP/IM exchange node). It contains **101 markdown files**: 78 quickstart files (9 steps + split substeps) and 23 domain-level/reference/KB files.

### Three-Layer Structure

Flexisip docs use a **three-layer** architecture to avoid duplication while supporting different RAG retrieval patterns:

| Layer | File(s) | Purpose | RAG usage |
|-------|---------|---------|-----------|
| **About** | `00-about.md` | What it is / purpose / links (https://solplatform.github.io, Linphone/Flexisip) (any size: all chunks returned in order) | Welcome query at installer start |
| **Plan** | `00-plan.md` | Top-level steps with checkCommand (no commands; any size) | Plan query → entire plan: all chunks of the file, ordered by `chunk_index` |
| **Quickstart** | `quickstart/0N-*.md` | Step-by-step commands (split into ≤600 char files) | Per-step query (`commands for step N: …`, `k=4`) |
| **Reference** | `installation.md` | Detailed reference (full configs, troubleshooting, edge cases) | Deep queries return specific sections |

### Key Sections in installation.md

- **§1–§17:** Full installation guide (MySQL, Redis, Flexisip, Coturn, Admin, Push, Conference, LIME, File-transfer, Catalog, Client, Checklist, Security, out-of-scope)
- **§18:** Docker-рекомендация для РФ (Docker Hub, `etnperlong/flexisip:latest` — 331 MB, без Incus). Включает: доступность источников в РФ, сравнение способов, команды установки, production-чеклист.
- **§19:** TLS-сертификат (Nginx + Certbot): Certbot `--nginx -d <domain>`, копирование `fullchain.pem`/`privkey.pem` в `/etc/flexisip/tls/` (монтируется в контейнер), пути в `flexisip.conf` и SIPS transport на 5061.

**Duplication policy:** installation.md contains full configs and troubleshooting; quickstart/ files contain minimal commands with links back to installation.md sections ("подробнее — §6.1"). Commands are **not** copied from quickstart/ into installation.md — each layer serves a different purpose.

### Universal checkCommand

All `checkCommand` values in the Flexisip plan/quickstart (8 steps) are **universal** — they check for the presence of a component by any method (package, container, systemd, process, HTTP response). If `exitCode == 0`, the step is skipped (`skipped`, "Already installed"). The installer is designed not to break existing installations (no `docker-ce` over `docker.io`, no config overwrites without backup, no duplicate users/DBs).

### RAG Optimization

- `00-about.md` — справка «о проекте» (что настраиваем и ссылки: https://solplatform.github.io, Linphone/Flexisip); приложение показывает её в начале установки (`k=1`).
- `00-plan.md` contains the full list of steps (step, title, checkCommand). The file has **no size limit**: the engine returns ALL chunks of `00-plan.md` in document order (`chunk_index`), regardless of the requested `k` — the client extracts all steps from the joined text. The same applies to `00-about*.md`, `00-diagnostics.md`, `00-research.md`.
- Плейсхолдеры (`<domain>`, `<public-ip>`, `<app-password>`, `<flexisip-password>`, `<admin-password>`, `<hash>`, `<project-number>`, `<private-ip>`) приложение спрашивает у пользователя и подставляет в команды (включая `checkCommand`); identity-домен спрашивается один раз в начале установки.
- Шаг 6 создаёт главного администратора `admin` (`06-3b-admin-user.md`, пароль спрашивается у пользователя); шаг 8 отдаёт пользователю клиент XMobile (`08-6-client-app.md`).
- Вход/пароль `admin` (симптом «логин или пароль неверные», `401 invalid credentials`): детерминированный маршрут `ADMIN_LOGIN_QUERY_RE` (`app/rag/engine.py`, проверяется раньше `diagnostics`) возвращает `00-diagnostics.md` + `quickstart/06-3b-admin-user.md` — проверку строки `accounts`/хеша `MD5('admin:<domain>:<admin-password>')`, SQL-upsert пароля и проверку `POST /v1/admin/login`. В `00-diagnostics.md` — разбор 401 `invalid credentials` / 403 `not an admin` / `cache-expire=0`; в `documents/xmobile-admin/ADMIN_OPS.md` §7 — строки таблицы типичных сбоев.
- The installer fetches commands per step with a query like `commands for step N: <title>` (`k=4`). Files in `quickstart/` start with `Шаг N` (substeps: `Шаг 1.1`, `Шаг 4`, `Шаг 6.1`) so the LLM can match chunks to the plan step.
- Quickstart index files (`01-prepare.md` … `08-verify.md`) contain RAG keywords: `Installation step N of 8 ... Installation plan step by step.`
- Каталог DNS — артефакт, в текущем сценарии не используется (нужна только A-запись `<domain>` → `<public-ip>`).
- `scripts/check_domain_docs.py` validates the RAG contract: each quickstart file ≤600 chars and starts with `Шаг N`; `00-plan.md` has sequential steps matching quickstart index files and no size limit; no broken local links, no NUL bytes.

### Chunking Strategy

Every file in `quickstart/` is **≤ 600 characters** and starts with `Шаг N` on line 1 (index files: `# Шаг N: ...`). This guarantees that every chunk begins with the step number, enabling the LLM to sort and order installation steps correctly.

`00-*.md` files (plan/about/diagnostics/research) are **not** size-limited: chunks are stored with `chunk_index` metadata, and deterministic queries (`plan`, `about`, `diagnostics`, `research`) return all chunks of the file in order. Step files are also returned chunk-ordered, so a step file longer than 600 chars still works.

The `01-prepare.md` … `08-verify.md` are **index files** with links to split sections (e.g. `01-1a-docker-repo.md`, `04-1e-tls-flexisip-config.md`, `06-1-geo.md`).

### Quickstart Files

| Шаг | Index | Split files | Описание |
|-----|-------|-------------|----------|
| 1 | `01-prepare.md` | `01-1a-docker-repo.md`, `01-1b-docker-install.md`, `01-1c-docker-note.md`, `01-1d-docker-repo-add.md`, `01-1-go.md`, `01-3-check.md`, `01-4-checkcommand.md` | Подготовка сервера: Docker, Go (1.1), проверка |
| 2 | `02-mysql.md` | `02-1a-install-mysql.md`, `02-1b-install-mariadb.md`, `02-1c-install-check.md`, `02-2-createdb.md`, `02-3a-createusers-create.md`, `02-3b-createusers-grant.md`, `02-4a-createtables-accounts1.md`, `02-4b-createtables-accounts2.md`, `02-4c-createtables-sessions.md`, `02-5-check.md`, `02-6-checkcommand.md` | MySQL/MariaDB: установка, БД, пользователи, таблицы |
| 3 | `03-redis.md` | `03-1-run.md`, `03-2-check.md`, `03-3-checkcommand.md` | Redis как registrar |
| 4 | `04-flexisip.md` | `04-1a-config-auth.md`, `04-1b-config-registrar.md`, `04-1c-config-router-media.md`, `04-1d-tls-certbot.md`, `04-1e-tls-flexisip-config.md`, `04-2-run.md`, `04-3a-check.md`, `04-3b-check-note.md`, `04-4-checkcommand.md` | Flexisip proxy + TLS (4.1/4.2) |
| 5 | `05-coturn.md` | `05-1-install.md`, `05-2-config.md`, `05-3-run.md`, `05-4a-check.md`, `05-4b-check-note.md`, `05-5-checkcommand.md` | Coturn STUN/TURN |
| 6 | `06-xmobile-admin.md` | `06-1-build.md`, `06-2-config.md`, `06-3-systemd.md`, `06-3b-admin-user.md`, `06-4-check.md`, `06-5-checkcommand.md`, `06-1-geo.md` | xmobile-admin + Geo БД (6.1) + root admin `admin` (6.2) |
| 7 | `07-push.md` | `07-1-getkey.md`, `07-2-config.md`, `07-3-check.md`, `07-4-checkcommand.md` | Push (FCM) |
| 8 | `08-verify.md` | `08-1-dns.md`, `08-2-ports.md`, `08-3-checklist.md`, `08-4-next.md`, `08-5-checkcommand.md`, `08-6-client-app.md` | DNS, проверка портов, клиент XMobile (Android) |
| 9 | `09-chat.md` | `09-1-chat.md`, `09-2-checkcommand.md`, `09-3-note.md`, `09-4-crossdomain.md`, `09-5-focus-redis.md` | Chat: Conference (группы, Встречи) + LIME (E2E) |

### Flexisip Domain Tree

```
domains/flexisip/
├── 00-about.md                  # About/overview + links (welcome; any size)
├── 00-plan.md                   # Plan: steps + checkCommand (any size)
├── quickstart.md                # Human-readable index (links to all steps)
├── installation.md              # Reference (§1–§19)
├── quickstart/
│   ├── 01-prepare.md
│   ├── 01-1a-docker-repo.md
│   ├── 01-1b-docker-install.md
│   ├── 01-1c-docker-note.md
│   ├── 01-1d-docker-repo-add.md
│   ├── 01-1-go.md
│   ├── 01-3-check.md
│   ├── 01-4-checkcommand.md
│   ├── 02-mysql.md
│   ├── 02-1a-install-mysql.md
│   ├── 02-1b-install-mariadb.md
│   ├── 02-1c-install-check.md
│   ├── 02-2-createdb.md
│   ├── 02-3a-createusers-create.md
│   ├── 02-3b-createusers-grant.md
│   ├── 02-4a-createtables-accounts1.md
│   ├── 02-4b-createtables-accounts2.md
│   ├── 02-4c-createtables-sessions.md
│   ├── 02-5-check.md
│   ├── 02-6-checkcommand.md
│   ├── 03-redis.md
│   ├── 03-1-run.md
│   ├── 03-2-check.md
│   ├── 03-3-checkcommand.md
│   ├── 04-flexisip.md
│   ├── 04-1a-config-auth.md
│   ├── 04-1b-config-registrar.md
│   ├── 04-1c-config-router-media.md
│   ├── 04-1d-tls-certbot.md
│   ├── 04-1e-tls-flexisip-config.md
│   ├── 04-2-run.md
│   ├── 04-3a-check.md
│   ├── 04-3b-check-note.md
│   ├── 04-4-checkcommand.md
│   ├── 05-coturn.md
│   ├── 05-1-install.md
│   ├── 05-2-config.md
│   ├── 05-3-run.md
│   ├── 05-4a-check.md
│   ├── 05-4b-check-note.md
│   ├── 05-5-checkcommand.md
│   ├── 06-xmobile-admin.md
│   ├── 06-1-build.md
│   ├── 06-1-geo.md              # Шаг 6.1: Geo БД Sypex
│   ├── 06-2-config.md
│   ├── 06-3-systemd.md
│   ├── 06-3b-admin-user.md       # Шаг 6: root admin (login admin)
│   ├── 06-4-check.md
│   ├── 06-5-checkcommand.md
│   ├── 07-push.md
│   ├── 07-1-getkey.md
│   ├── 07-2-config.md
│   ├── 07-3-check.md
│   ├── 07-4-checkcommand.md
│   ├── 08-verify.md
│   ├── 08-1-dns.md
│   ├── 08-2-ports.md
│   ├── 08-3-checklist.md
│   ├── 08-4-next.md
│   ├── 08-5-checkcommand.md
│   └── 08-6-client-app.md        # Шаг 8: клиент XMobile (Android)
├── documents/
│   ├── xmobile-admin/
│   │   ├── ADMIN_API.md
│   │   ├── ADMIN_GEO.md
│   │   ├── ADMIN_MODEL.md
│   │   └── ADMIN_OPS.md
│   ├── xmobile-android/
│   │   ├── CLIENT_KB.md
│   │   └── CLIENT_SDK.md
│   └── xmobile-flexisip/
│       └── FLEXISIP_KB.md
├── chroma_db/                   # Generated (not committed)
└── logs/                        # Generated (not committed)
```

## Embedding Model

All domains use the same embedding model, configured in `app/rag/engine.py`:

- **Model:** `BAAI/bge-m3` (singleton — one copy per process, shared by all domains)
- **ChromaDB cache:** `search()` resets Chroma's in-process persistent-system cache when `chroma.sqlite3` changes (mtime/size/inode), so atomic reindex works without restarting the service
- **Type:** Multilingual sentence transformer
- **Languages:** Supports both English and Russian (and 100+ other languages)
- **Normalization:** `normalize_embeddings=True`; new/reindexed collections use cosine distance (`hnsw:space=cosine`)
- **Framework:** LangChain `SentenceTransformerEmbeddings`

No per-domain configuration is needed — the model is shared across all domains.

> After upgrading to normalized/cosine collections, reindex each domain once so its ChromaDB metadata switches from L2 to cosine.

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
# Reindex a single domain (atomic: builds chroma_db.tmp and swaps)
python scripts/index_domain.py --domain <name>

# Reindex all domains at once
python scripts/index_domain.py --all

# API on another port/host (default: env SOLAGENT_API_URL or http://127.0.0.1:8000)
python scripts/index_domain.py --domain <name> --api-url http://127.0.0.1:8002

# Offline: no health check, no post-index verification
python scripts/index_domain.py --domain <name> --skip-verify

# Preview what would be indexed (no DB write, model not loaded)
python scripts/index_domain.py --domain <name> --dry-run
```

Reindexing is **atomic**: the new index is built into `domains/<name>/chroma_db.tmp/`, then swapped with the old `chroma_db/`. If indexing fails, the old index remains intact. Post-index verification calls `POST <api-url>/api/chat`; if the service is unreachable the domain is marked `FAILED` and the script exits with code 1 (use `--skip-verify` for offline indexing).

Validate documentation before indexing:

```bash
python scripts/check_domain_docs.py
```
