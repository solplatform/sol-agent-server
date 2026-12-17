#!/bin/bash
set -e
cd "$(dirname "$0")"
source .venv/bin/activate
# Без --reload: рестарты сбрасывают прогретую модель эмбеддингов и рвут запросы
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
