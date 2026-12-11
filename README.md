# SolAgent

A Python FastAPI project for multi-domain knowledge base management.

## Getting Started

```bash
# Create a virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy the configuration file
cp .env.example .env

# Start the server
uvicorn app.main:app --reload
```

The server will be available at `http://0.0.0.0:8000`.

## Adding a New Domain

Each domain is a folder under `domains/` containing knowledge base documents (`.md`, `.pdf`). Documents are indexed into a per-domain ChromaDB and queried via the `/api/chat` endpoint. To add a domain, create `domains/<name>/documents/`, place your files, run `python scripts/index_domain.py --domain <name>`, and verify with a curl request. Full guide with examples: [domains/README.md](domains/README.md).
