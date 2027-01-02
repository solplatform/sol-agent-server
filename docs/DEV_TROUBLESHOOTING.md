# Dev Environment (Local Machine) — ChromaDB 500 Diagnostics

> **Historical document (snapshot as of 2026-12-13). Current code state and
> architecture — in [PROJECT.md](PROJECT.md). Some facts below have already changed:
> `start-dev.sh` no longer contains `--reload`; in-memory Chroma cache (`_db_cache`)
> has been removed (`search()` always opens a fresh `Chroma`); collection UUID changes
> with each reindex. Personal data has been replaced with placeholders.

**Diagnostics date:** 2026-12-13
**Machine:** `<dev-machine>` (`<dev-lan-ip>`)
**Goal:** Record facts for diagnosing periodic 500s (ChromaDB collection not found)

---

## 1. How uvicorn is Running

### Actual launch command (current process, PID 331383):
```
uvicorn app.main:app --host 0.0.0.0 --port 8000
```
- Launched via systemd user-service: `sol-agent.service`
- **Without `--reload`** (current process)
- Working directory: `/home/<user>/Projects/sol-agent-server` (confirmed via `/proc/331383/cwd`)
- Python: `/home/<user>/Projects/sol-agent-server/.venv/bin/python3`

### start-dev.sh (script for manual launch, at time of diagnostics):
```bash
#!/bin/bash
source .venv/bin/activate
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
- **Contained `--reload`** at time of diagnostics; now `--reload` removed from `start-dev.sh`
  (restarts reset the warmed embedding model and break requests)

### systemd service (fact from journalctl):
- `restart counter is at 65` — service restarted 65 times
- Dec 13 09:37: `address already in use` — conflict on restart (old process did not release port in time)
- After failure — auto-restart after 5 seconds

### Memory:
- RSS: ~2.4 GiB (15.1% of 15 GiB total)
- OOM-kill: **not detected** (`dmesg -T | grep -i oom` — empty)
- Swap: 2.3 GiB used out of 15 GiB

---

## 2. How ChromaDB is Created

### File: `app/rag/engine.py` (state as of 2026-12-13; structure now changed — see PROJECT.md)

### `load_domain()` — creating a new collection (lines 71-86):
```python
def load_domain(self, domain_name: str) -> Chroma:
    ...
    db_path = domain_path / 'chroma_db'
    ...
    db = Chroma.from_documents(
        documents=split_docs,
        embedding=self.embeddings,
        persist_directory=str(db_path)
    )
    # collection_name NOT passed — default value used ("default")
```

### `load_domain_existing()` — loading an existing collection (lines 88-101):
```python
def load_domain_existing(self, domain_name: str) -> Chroma:
    ...
    db = Chroma(
        persist_directory=str(db_path),
        embedding_function=self.embeddings,
        collection_name="langchain"  # <-- "langchain" explicitly passed
    )
```

### `search()` — entry point (lines 134-159):
```python
def search(self, domain_name: str, question: str, k: int = 4) -> list[dict]:
    domain_path = self._get_domain_path(domain_name)
    db_path = domain_path / 'chroma_db'
    if db_path.exists():
        db = self.load_domain_existing(domain_name)  # <-- always calls load_domain_existing
    else:
        db = self.load_domain(domain_name)
```

### Cache:
- `_db_cache: dict[str, Chroma]` in `RAGEngine` (instance)
- `_rag_cache: dict[str, RAGEngine]` in `chat.py` (module level)
- Both — in-memory, **do not survive process restart**

### Path:
- `db_path = domain_path / 'chroma_db'`
- `domain_path = Path(__file__).resolve().parent.parent.parent / 'domains' / domain_name`
- `Path(__file__).resolve()` → absolute path
- **Path is absolute** — problem is not with relative path

---

## 3. Uvicorn Logs — ChromaDB Errors

### Log file: `logs/app.log`

### Key errors (Dec 13):
```
2026-12-13 09:15:15,960 - ERROR - RAG error: Error getting collection: Collection [d404d5de-21bf-400c-8427-9df47d3df974] does not exist.
2026-12-13 09:18:47,562 - ERROR - RAG error: Error getting collection: Collection [d404d5de-21bf-400c-8427-9df47d3df974] does not exist.
2026-12-13 09:19:05,130 - ERROR - RAG error: Error getting collection: Collection [d404d5de-21bf-400c-8427-9df47d3df974] does not exist.
```

### After restart (09:37) — no errors:
```
2026-12-13 09:39:13,154 - INFO - Chat request: domain=flexisip, question=test...
2026-12-13 09:39:23 - LangChainDeprecationWarning: The class `Chroma` was deprecated...
2026-12-13 09:39:24 - INFO: 127.0.0.1:41662 - "POST /api/chat HTTP/1.1" 200 OK
```

### Restart history (journalctl):
```
Dec 13 09:37:33 sol-agent.service: Scheduled restart job, restart counter is at 64.
Dec 13 09:37:34 ... error while attempting to bind on address ('0.0.0.0', 8000): address already in use
Dec 13 09:37:34 sol-agent.service: Failed with result 'exit-code'.
Dec 13 09:37:39 sol-agent.service: Scheduled restart job, restart counter is at 65.
Dec 13 09:37:40 ... Uvicorn running on http://0.0.0.0:8000
```

---

## 4. Health Check

### Local (127.0.0.1:8000):
```
curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8000/api/health
→ 200
```

### Response body:
```json
{"status": "ok"}
```

### From server (`<dev-lan-ip>:8000`):
- Not checked (no SSH to home machine from terminal)
- nginx on server proxies to `<dev-lan-ip>:8000`

---

## 5. ChromaDB on Disk

### Path: `/home/<user>/Projects/sol-agent-server/domains/flexisip/chroma_db/`
```
41876201-3c11-4bd7-aad2-8e54771fcd91/   ← collection on disk (UUID, BEFORE reindex)
chroma.sqlite3                            ← metadata
```

### Collection contents:
```
data_level0.bin  (423 KB)
header.bin       (100 bytes)
length.bin       (400 bytes)
link_lists.bin   (0 bytes)
```

### UUID mismatch:
- On disk (before reindex): `41876201-3c11-4bd7-aad2-8e54771fcd91` (created by `Chroma.from_documents()` with `collection_name="default"`)
- In error: `d404d5de-21bf-400c-8427-9df47d3df974`
- **Different UUIDs** — collection with UUID `d404d5de...` does not exist
- **After reindex** UUID on disk: `a34559e3-79a2-47dd-ae10-af0e11747206` (collection `langchain`; UUID changes with each reindex — this is a historical value)

---

## 6. Disk

```
Filesystem          Size   Used   Avail  Use%  Mounted on
/dev/nvme0n1p6      257G   116G   128G   48%   /
/home/<user>/.Private 257G  116G   128G   48%   /home/<user>
```
- Disk not full (48%)

---

## 7. Network

- nginx on server → `<dev-lan-ip>:8000`
- Frontend connects from `<client-ip>` (visible in uvicorn logs)
- Port 8000 is listening on `0.0.0.0`

---

## Conclusion: Why 500s are Periodic on Dev

### Root Cause: collection_name mismatch

1. `Chroma.from_documents()` creates a collection with default name (`"default"`)
2. `load_domain_existing()` looks for a collection named `"langchain"` (explicitly passed)
3. On first request after start: `search()` → `db_path.exists()` → `load_domain_existing()` → error (collection "langchain" does not exist)
4. **BUT**: if `load_domain()` was called earlier and collection "default" created, cache `_db_cache` contains a reference to it — subsequent requests work through cache
5. On **process restart** (systemd restart, crash, manual stop/start) — cache is cleared
6. Next request after restart → `load_domain_existing()` → looks for "langchain" → not found → **500**

### Why periodic:
- Cache works while process is alive
- On each restart (systemd restart counter: 65) — cache is cleared
- After restart, first request to `search()` goes through `load_domain_existing()` (since `chroma_db/` already exists on disk) → error
- If manually calling `reindex_domain()` → `load_domain()` → creates collection "default" → caches → works

### Impact of `--reload`:
- When launched via `start-dev.sh` with `--reload` — uvicorn restarts on any file changes in the project
- This leads to frequent restarts and, consequently, frequent 500s after each restart
- Current process is launched **without** `--reload` (via systemd); at time of diagnostics `start-dev.sh` contained `--reload` (now removed)

### Factors that are NOT the cause:
- ~~OOM~~ — not detected
- ~~Relative path~~ — path is absolute (`Path(__file__).resolve()`)
- ~~Disk full~~ — 48%
- ~~Network~~ — health 200, requests pass

---

## Solution

### Problem: mismatch `collection_name`

`Chroma.from_documents()` created a collection with default name `"default"`, and `load_domain_existing()` looked for `"langchain"`. After each process restart, the first request went through `load_domain_existing()` → collection not found → **500**.

### Fix in `app/rag/engine.py`:

1. **`load_domain()`** (lines 80-84): added `collection_name="langchain"` to `Chroma.from_documents()`
2. **`reindex_domain()`** (lines 117-121): added `collection_name="langchain"` to `Chroma.from_documents()`
3. **`load_domain_existing()`** (lines 95-99): `collection_name="langchain"` was already there — kept as is

### Reindex:
```
python scripts/index_domain.py --domain flexisip
→ 8 files -> 137 chunks in 120.95s
```

### sqlite3 check:
```
SELECT name, id FROM collections;
→ name=langchain  id=a34559e3-79a2-47dd-ae10-af0e11747206
```

### Test after restart:
```
curl -X POST http://127.0.0.1:8000/api/chat -d '{"domain":"flexisip","question":"test","k":1}'
→ HTTP_CODE: 200
→ chunks: 1 result (installation.md, score: 0.2448)
```

**Result: 500s eliminated. First request after restart returns 200.**

### Note:
- At time of diagnostics `start-dev.sh` contained `--reload`; now `--reload` removed — restarts reset the warmed embedding model and break requests. Use systemd without `--reload` for production.
- `reindex_domain()` now does atomic reindex: build in `chroma_db.tmp/` → swap → remove old `chroma_db/` (on error, old index remains).
