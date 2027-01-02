#!/bin/bash
set -e
cd "$(dirname "$0")"
source .venv/bin/activate
# Prod: localhost only (outside — nginx on 443 → 127.0.0.1:8002)
exec uvicorn app.main:app --host 127.0.0.1 --port 8002
