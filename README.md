# SolAgent

Python-проект на FastAPI для работы с доменами (базами знаний).

## Запуск

```bash
# Создаём виртуальное окружение
python3 -m venv .venv
source .venv/bin/activate

# Устанавливаем зависимости
pip install -r requirements.txt

# Копируем файл настроек
cp .env.example .env

# Запускаем сервер
uvicorn app.main:app --reload
```

Сервер откроется на `http://0.0.0.0:8000`

## Adding a New Domain

Each domain is a folder under `domains/` containing knowledge base documents (`.md`, `.pdf`). Documents are indexed into a per-domain ChromaDB and queried via the `/api/chat` endpoint. To add a domain, create `domains/<name>/documents/`, place your files, run `python scripts/index_domain.py --domain <name>`, and verify with a curl request. Full guide with examples: [domains/README.md](domains/README.md).
