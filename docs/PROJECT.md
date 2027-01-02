# SolAgent — Project Architecture

## Overview

SolAgent is a RAG agent with multi-LLM support (OpenAI, GigaChat, DeepSeek, Grok) and local knowledge bases per domain.

**Tech Stack:**
- **Client:** Flutter (Dart) — Linux, Android, iOS, Web
- **Server:** Python 3.12 + FastAPI — RAG, ChromaDB
- **SSH:** dartssh2 — terminal and server management

---

## Environment Architecture

| Environment | Domain | Port | Where Running | Purpose |
|-------------|--------|------|---------------|---------|
| **Dev** | `dev.solplatform.pro` | → `<dev-lan-ip>:8000` | Local machine | Development |
| **Prod** | `api.solplatform.pro` | → `127.0.0.1:8002` | Server (`<prod-server>`) | Production |

### Network Diagram

```
┌─────────────────────────────────────────────────────────┐
│  Internet                                                  │
└────────────┬───────────────────────────┬────────────────┘
              │                           │
      dev.solplatform.pro          api.solplatform.pro
      (SSL: Lets Encrypt)          (SSL: Lets Encrypt)
               │                           │
               ▼                           ▼
┌─────────────────────────┐  ┌──────────────────────────────┐
│  Nginx on server         │  │  Nginx on server             │
│  :443 → <dev-lan-ip>:8000│  │  :443 → 127.0.0.1:8002       │
└────────────┬────────────┘  └────────────┬─────────────────┘
              │                             │
              ▼                             ▼
┌─────────────────────────────────────────┐  ┌──────────────────────────────┐
│  Local machine                          │  │  Server (<prod-server>)       │
│  uvicorn :8000 (systemd, no --reload)   │  │  <deploy-path>/sol-agent-server/ │
│  start-dev.sh: uvicorn :8000, no --reload│  │  uvicorn 127.0.0.1:8002       │
│                                          │  │  (start-prod.sh)              │
└─────────────────────────────────────────┘  └──────────────────────────────┘
```

---

## Server Architecture (Thin Server)

The server is **RAG retrieval only**. No LLM calls, SSH, or tools on the backend.

```
app/
├── main.py              # FastAPI app, CORS, lifespan
├── config.py            # pydantic-settings (.env)
├── core/
│   ├── logging.py       # Unified logger `solagent`: console + RotatingFileHandler (logs/app.log)
│   └── security.py      # Reserved for auth (currently empty; no authentication)
├── api/routes/
│   ├── health.py        # GET /api/health
│   ├── domains.py       # GET /api/domains
│   └── chat.py          # POST /api/chat — RAG retrieval only (sync, threadpool)
├── domains/manager.py   # Domain list/validation (ignores `_`/`.`)
├── models/schemas.py    # Pydantic schemas (k: 1..50, question ≤4000)
├── rag/engine.py        # RAG: split -> embed (singleton) -> ChromaDB -> search
└── __init__.py          # pysqlite3 monkey-patch (if installed)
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
  domain: 1..64 chars; question: 1..4000; k: 1..50 (default 4)
→ {"domain": "flexisip", "chunks": [{"text", "source", "score"}]}
Errors: 404 — domain not found; 500 — internal RAG error (details only in `logs/app.log`,
client receives `Internal RAG error (see server logs)`).
```

**Domains**
```
GET /api/domains
→ {"domains": ["flexisip"]}
```

---

## RAG Pipeline

```
Documents (.md, .txt, .pdf)
    │
    ▼
[Parser] native UTF-8 (.md/.txt) + pypdf (.pdf; parse errors → warning, file skipped)
    │
    ▼
[Splitter] RecursiveCharacterTextSplitter
    chunk_size=600, overlap=150
    │
    ▼
[Embeddings] BAAI/bge-m3 (singleton per process, normalize_embeddings=True)
    │
    ▼
[ChromaDB] persist → domains/{name}/chroma_db/ (collection "langchain", cosine)
    reindex is atomic: chroma_db.tmp/ → swap → chroma_db/
    │
    ▼
[Search] fresh Chroma from disk → similarity_search_with_relevance_scores
    k = min(k, num_chunks); optional RAG_MIN_SCORE
    │
    ▼
[Answer] chunks → client generates answer via LLM
```

- Directories/files starting with `_` or `.` are ignored, as are `chroma_db/` and `logs/`.
- One `RAGEngine` per process; `search()` opens a fresh `Chroma` from disk and resets
  ChromaDB's internal cache (`SharedSystemClient.clear_system_cache()`) when
  `chroma.sqlite3` changes (mtime/size/inode) — reindex without restart does not cause
  "Collection does not exist" or "Missing metadata segment".
  The `/api/chat` endpoint is synchronous: FastAPI executes it in a threadpool (encode/search do not block the event loop).
- **Step-expansion for installer:** if question contains `commands`/`step N`,
  returns ALL split files `quickstart/NN-<digit>*.md` (except `*checkcommand*`) in
  filename order — client `k=4` is insufficient for steps spanning 5–11 files. Disable
  with `RAG_STEP_EXPANSION=false`.
- **Deterministic routes** (`_fixed_sources`, file returned in full, in `chunk_index` order,
  no score cutoff): `diagnostics`/`troubleshoot` → `00-diagnostics.md`;
  `research`/audit → `00-research.md`; `installation plan` → `00-plan.md`;
  `about`/`overview` (+ `lang=xx` → `00-about.xx.md`) → `00-about.md`;
  `client app`/invitation → `quickstart/08-6-client-app.md`; server check → `quickstart/08-7-server-check.md`.
  Separate route for admin login/password (`ADMIN_LOGIN_QUERY_RE`, checked before `diagnostics`):
  returns `00-diagnostics.md` + `quickstart/06-3b-admin-user.md` (checks `accounts` line
  and SQL-upsert of password).

---

## Domain Structure

> Full guide: [domains/README.md](../domains/README.md)

```
domains/{name}/
├── 00-plan.md           # Installer plan: N steps + checkCommand (any size: all chunks returned in order)
├── quickstart.md        # Human-readable step index (links)
├── quickstart/          # RAG-oriented files: each ≤600 chars, line 1 = "Step N..."
│   ├── 01-prepare.md … 08-verify.md   # Step index files
│   └── 01-1a-*.md, 04-1e-*.md, 06-1-geo.md, ...
├── installation.md      # Reference (§1–§19): full configs, troubleshooting
├── documents/           # Loaded files (.md, .txt, .pdf; any nesting)
├── chroma_db/           # ChromaDB vector DB (ignored)
├── logs/                # Indexing logs (ignored)
└── README.md            # Domain description (optional)
```

Three-layer structure (plan / quickstart / reference), RAG contract (quickstart ≤600 chars; 00-*.md no limit,
`Step N` on first line) and validator `scripts/check_domain_docs.py` are described in
[domains/README.md](../domains/README.md).

---

## Configuration (.env)

| Variable | Default | Purpose |
|----------|---------|---------|
| `APP_NAME` | `SolAgent` | FastAPI title |
| `DEBUG` | `false` | FastAPI debug (keep `false` in production) |
| `HOST` / `PORT` | `0.0.0.0` / `8000` | Informational (actual values set in `uvicorn`) |
| `RAG_MIN_SCORE` | `0.0` | Minimum relevance score for chunks (0 = no cutoff); for cosine score ∈ [-1, 1] |
| `RAG_STEP_EXPANSION` | `true` | For `commands for step N` queries, return all split files for step N (k ignored) |

No LLM variables in `.env`: server is retrieval-only, LLM is called on the client.

---

## Domain Indexing

```bash
# Single domain (service must be reachable for post-index verification)
python scripts/index_domain.py --domain flexisip

# All domains
python scripts/index_domain.py --all

# API on another port/host (prod: 127.0.0.1:8002)
python scripts/index_domain.py --domain flexisip --api-url http://127.0.0.1:8002

# Offline indexing without health check and post-verification
python scripts/index_domain.py --domain flexisip --skip-verify

# Dry-run (show only, no write; embedding model not loaded)
python scripts/index_domain.py --domain flexisip --dry-run
```

- Default API URL: env `SOLAGENT_API_URL` or `http://127.0.0.1:8000`.
- Atomic reindex: build in `chroma_db.tmp/` → swap → remove old `chroma_db/`
  (on error, old index remains).
- If the service is unavailable (and `--skip-verify` not passed) — domain marked FAILED, exit code 1.
- Before indexing, run `python scripts/check_domain_docs.py` (docs/RAG contract validator).

---

## Client (Flutter)

### Backend URL

| Mode | URL | Where |
|------|-----|-------|
| Debug | `https://dev.solplatform.pro` | Nginx → local machine:8000 |
| Release | `https://api.solplatform.pro` | Nginx → server:8002 |

### SSH Module (Phase 3)
- Key generation (RSA/ED25519)
- Storage in secure storage
- Bootstrap on server
- Terminal (xterm + dartssh2)

### Tools and HITL (Phase 4)
- `read_file` — safe
- `write_file` — dangerous (HITL)
- `systemctl_status` — safe
- `systemctl_restart` — dangerous (HITL)
- `get_logs` — safe
- `check_ports` — safe
- `validate_config` — safe

---

## Running

### Server (local)
```bash
cd sol-agent-server
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
./start-dev.sh
# or manually: uvicorn app.main:app --host 0.0.0.0 --port 8000
```
> **Important:** do not use `--reload`: restarts reset the warmed embedding model
> (bge-m3 ~2+ GB) and break requests. `start-dev.sh` starts uvicorn without `--reload`.

### Server (production on server)
```bash
cd /path/to/sol-agent-server
./start-prod.sh
# or manually: .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8002
```
Nginx proxies `api.solplatform.pro:443 → 127.0.0.1:8002`.

### Client
```bash
cd sol-agent
flutter run -d linux      # Debug
flutter run -d linux --release  # Release
```

### Nginx (update after changes)
```bash
sudo nginx -t && sudo systemctl reload nginx
```

---

## Phase Status

| Phase | Description | Status |
|-------|------------|--------|
| 1 | Multi-domain architecture | ✅ Closed |
| 2 | First domain Flexisip (RAG) | ✅ Closed |
| 3 | SSH client and tools in Flutter (RSA/ED25519, terminal, bootstrap) | ✅ Closed |
| 4 | Agent on frontend (function-calling, RAG tool, loop breaker, history) | ✅ Closed |
| 5 | Admin section (training) | ⏸ Deferred (not needed for open-source, docs instead) |
| 6 | Flutter app (UX improvements: settings, domains, LLM profiles, useRetrieval, domain dropdown, cleanup) | ✅ Closed |
| 7 | Universality (docs/README for domains, docs/TOOLS.md, docs/LOGGING.md) | ✅ Closed |

---

## Known Issues and Solutions

> Historical diagnostics (2026-12-13) — in [DEV_TROUBLESHOOTING.md](DEV_TROUBLESHOOTING.md).

### Periodic ChromaDB 500s (collection_name mismatch)

**Status:** Fixed.

**Problem (historical):** `Chroma.from_documents()` created a collection with default name `"default"`, but search looked for `"langchain"` → after restart, first request returned 500.

**Solution (current code state):**
- `collection_name="langchain"` is used uniformly at collection creation/opening (`app/rag/engine.py`).
- `search()` always opens a fresh `Chroma(...)` from disk — in-memory Chroma cache removed,
  so reindex without restart does not cause `Collection does not exist`.
- Reindex: `python scripts/index_domain.py --domain flexisip [--api-url URL | --skip-verify]`.
- `--reload` removed from `start-dev.sh`: restarts are unnecessary (reset warmed model and break requests).

### Stale collection after reindex (without restart)

**Status:** Fixed. `search()` does not use Chroma cache: at each search, a fresh instance is created from `chroma_db/`.
Reindex is atomic (`chroma_db.tmp/` → swap), so search either sees the old index or the new one.

**Test without restarting Uvicorn:**
```bash
python scripts/index_domain.py --domain flexisip
curl -s -X POST http://127.0.0.1:8000/api/chat \
  -H 'Content-Type: application/json' \
  -d '{"domain":"flexisip","question":"test","k":1}'
# → 200 OK (not 500)
```

### Full verification during reindex

**Status:** Fixed (improved).

Script `scripts/index_domain.py`:
1. **Pre-index health check** — `GET <api-url>/api/health` (3 attempts, 2s delay).
2. **Indexing** — `reindex_domain()` (atomic, build in `chroma_db.tmp/`).
3. **Post-index verification** — `POST <api-url>/api/chat` (200 + non-empty chunks).

`--api-url` (or env `SOLAGENT_API_URL`) sets the API address (prod: `http://127.0.0.1:8002`).
If the service is unavailable — domain marked FAILED, exit code 1; for offline indexing
use `--skip-verify`.

### Uvicorn restart loop (`address already in use`)

**Status:** Fixed (procedure).

**Symptom:** in `logs/app.log` every ~6 seconds pairs of `Starting SolAgent` / `Stopping application`;
`systemctl status solagent` (prod) or `systemctl --user status sol-agent.service` (dev) —
`activating (auto-restart)`, restart counter growing by thousands; in journal —
`[Errno 98] error while attempting to bind on address ... address already in use`.

**Cause:** port (dev `:8000`, prod `:8002`) already occupied by an orphaned/manual `uvicorn`
(`./start-dev.sh`, `nohup uvicorn ...`) launched outside systemd, while the unit with `Restart=always`
infinately tries to bind the same port. The live process serves **old code from memory**
(uvicorn does not re-read Python on the fly) — new DB + old engine regex.

**Check/fix:**
```bash
ss -tlnp | grep -E ':8000|:8002'                  # who holds the port
systemctl --user status sol-agent.service         # dev: restart loop?
ps -o pid,lstart,cmd -p <pid>                     # orphaned process
kill <pid>                                        # systemd will immediately take the port with fresh code
systemctl --user is-active sol-agent.service && curl -s http://127.0.0.1:8000/api/health
```

**Rule:** dev backend (`:8000`) lives under user-unit `sol-agent.service`
(`~/.config/systemd/user/sol-agent.service`), prod (`:8002`) — under systemd-unit
`solagent.service` on the server. Do not launch a second `uvicorn` on the same port; after
changes to `app/`/`engine.py`, restart the unit, not spawn more processes.
