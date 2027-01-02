#!/bin/bash
set -e
cd "$(dirname "$0")"
source .venv/bin/activate
# Without --reload: restarts reset the warmed embedding model and break requests
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
