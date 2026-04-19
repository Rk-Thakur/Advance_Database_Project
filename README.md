# Serverless Database Cold Start Mitigation via Predictive State Preloading

Prototype project for simulating serverless-style cold starts and reducing first-request latency using predictive cache preloading.

## What This Project Does

- Simulates cold start by clearing warm Redis keys (`warm:*`).
- Logs workload/access history in PostgreSQL (`access_log`).
- Predicts hot items from recent history (frequency-based top-K).
- Preloads predicted items into Redis.
- Compares baseline strategies:
  - no preload
  - static preload
  - predictive preload
- Visualizes results in a React UI (charts + KPI summary).

## Stack

- Backend: FastAPI + Python
- Database: PostgreSQL
- Cache: Redis
- Frontend: React + Vite + Recharts
- Container runtime: Docker Compose

---

## Quick Start (Docker: recommended)

This starts **Postgres + Redis + App (API + built frontend)**.

```bash
cd /Users/ranjanthakur/Desktop/Advance_Database_Project
docker compose up -d --build
```

Open:

- UI: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- API docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- Health: [http://127.0.0.1:8000/health](http://127.0.0.1:8000/health)

Check status:

```bash
docker compose ps
```

Stop:

```bash
docker compose down
```

---

## Local Development (hot reload)

Use this if you want fast iteration without rebuilding Docker image every edit.

### 1) Start services (Postgres + Redis)

```bash
cd /Users/ranjanthakur/Desktop/Advance_Database_Project
docker compose up -d postgres redis
```

### 2) Install dependencies

Python:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Node:

```bash
npm install
cd frontend && npm install && cd ..
```

### 3) Run API + React together

From project root:

```bash
npm run dev
```

This runs:

- FastAPI on `http://127.0.0.1:8000`
- React dev server on `http://127.0.0.1:5173`

---

## Environment Variables

Copy default env file if needed:

```bash
cp .env.example .env
```

Defaults in `.env.example` are for local non-Docker Python scripts (localhost DB/Redis).

In Docker Compose, app service uses:

- `POSTGRES_HOST=postgres`
- `REDIS_HOST=redis`

---

## Main Commands

### Verify DB and cache

```bash
source .venv/bin/activate
python scripts/verify_connections.py
```

### Generate workload (CLI)

```bash
python scripts/generate_workload.py --profile burst_hot --seed 1
```

### Inspect access log

```bash
python scripts/inspect_access_log.py --top 10
```

### Simulate cold start

```bash
python scripts/simulate_cold_start.py --idle-seconds 2
```

### Run benchmark (CLI)

```bash
python scripts/run_benchmark.py --trials 25 --burst 50 --plot results/benchmark.png
```

---

## UI Workflow (recommended demo order)

1. Generate workload (UI panel) or run script once.
2. Cold start.
3. Predictive preload.
4. Product read.
5. Run benchmark and inspect charts/KPIs.
6. Compare recent benchmark history cards.

---

## Project Structure

```text
api/            FastAPI routes (health, cold start, preload, benchmark, workload)
src/            Core logic (db/cache access, predictor, preload, benchmark lib)
scripts/        CLI utilities for verify/workload/cold-start/benchmark
frontend/       React source (Vite)
static/         Built frontend assets served by FastAPI
sql/init.sql    Schema + seed data
Dockerfile      Multi-stage build (frontend build + backend runtime)
docker-compose.yml
```

---

## Common Issues

### 1) Vite proxy/API errors: `ECONNREFUSED 127.0.0.1:8000`

Cause: API is not running.

Fix:

- Run `npm run dev` from project root, or
- Start API separately with:

```bash
bash scripts/run_api.sh
```

### 2) Uvicorn command typo

Wrong:

```bash
uvicorn api.main:app --reload--app-dir /path/to/project
```

Correct:

```bash
uvicorn api.main:app --reload --app-dir /path/to/project
```

### 3) `ModuleNotFoundError: psycopg`

Use venv:

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

### 4) Docker rebuild question

If you changed `api/`, `src/`, `frontend/`, `requirements.txt`, or `Dockerfile`, rebuild:

```bash
docker compose up -d --build
```

---

## Notes

- This is a prototype focused on measurable cold-start mitigation behavior.
- Predictor is intentionally simple (frequency-based top-K) for clear, reproducible baseline experiments.
# Advance_Database_Project
