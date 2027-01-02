# SolAgent

- 🌐 [solplatform.github.io](https://solplatform.github.io)
- 📄 [About](https://solplatform.github.io/about.html)

A Python FastAPI project for multi-domain knowledge base management (retrieval-only RAG:
no LLM calls on the backend — the client generates answers via its own LLM).

## Getting Started

```bash
# Create a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies (pinned versions)
pip install -r requirements.txt

# Copy the configuration file
cp .env.example .env

# Start the server (no --reload: restarts reset the embedding model and drop requests)
./start-dev.sh
# or: uvicorn app.main:app --host 0.0.0.0 --port 8000
```

The server will be available at `http://0.0.0.0:8000`.

## API

- `GET /api/health` → `{"status": "ok"}`
- `GET /api/domains` → `{"domains": ["flexisip"]}`
- `POST /api/chat` — body `{"domain": "flexisip", "question": "...", "k": 4}`
  → `{"domain": "flexisip", "chunks": [{"text", "source", "score"}]}`

> No authentication yet (see `app/core/security.py`); restrict access at the nginx /
> firewall level in production.

## Documentation

- [docs/PROJECT.md](docs/PROJECT.md) — architecture, environments, RAG pipeline, known issues
- [docs/DEV_TROUBLESHOOTING.md](docs/DEV_TROUBLESHOOTING.md) — historical 500 ChromaDB diagnostics
- [domains/README.md](domains/README.md) — domain knowledge base guide (plan / quickstart / reference)

## Adding a New Domain

Each domain is a folder under `domains/` containing knowledge base documents (`.md`, `.txt`, `.pdf`).
Documents are indexed into a per-domain ChromaDB and queried via the `/api/chat` endpoint.

```bash
mkdir -p domains/<name>/documents
# place files, then validate docs (if domain has quickstart/plan structure) and index:
python scripts/check_domain_docs.py
python scripts/index_domain.py --domain <name>
# API on another port (e.g. prod 8002) / offline:
python scripts/index_domain.py --domain <name> --api-url http://127.0.0.1:8002
python scripts/index_domain.py --domain <name> --skip-verify
```

Full guide with examples: [domains/README.md](domains/README.md).
