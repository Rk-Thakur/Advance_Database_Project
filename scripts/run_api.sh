#!/usr/bin/env bash
# Start FastAPI with correct flags (avoids typos like --reload--app-dir).
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$(pwd)"
exec "$ROOT/.venv/bin/uvicorn" api.main:app --reload --host 127.0.0.1 --port 8000 --app-dir "$ROOT"
