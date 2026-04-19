"""Optional FastAPI demo: trigger cold start, preload, single product read."""

import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT_DIR = Path(__file__).resolve().parents[1]
STATIC_DIR = ROOT_DIR / "static"

sys.path.insert(0, str(ROOT_DIR))

from src.benchmark_lib import run_strategy_comparison, summaries_to_json
from src.data_access import get_product
from src.idle_simulator import cold_start_after_idle
from src.predictor import predict_top_k
from src.preload import preload_items
from src.workload_runner import WorkloadProfile, run_product_read_workload

app = FastAPI(title="Serverless cold-start demo")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ColdStartBody(BaseModel):
    idle_seconds: float = Field(0.0, ge=0, description="Optional idle window before clearing warm cache")


class BenchmarkRunBody(BaseModel):
    trials: int = Field(20, ge=1, le=120, description="Cold-start cycles per strategy")
    burst: int = Field(35, ge=1, le=200, description="Reads per trial after preload")
    hot_ids: list[int] = Field(default_factory=lambda: [1, 2, 3, 4, 5])
    k: int = Field(20, ge=1, le=200)
    static_start_id: int = Field(150, ge=1, le=500)
    idle_seconds: float = Field(0.0, ge=0)
    seed: int | None = Field(None, description="Optional RNG seed for reproducible charts")


class WorkloadGenerateBody(BaseModel):
    profile: str | None = Field(
        default=None,
        description="Optional preset: burst_hot or mixed_catalog. If omitted, custom params are used.",
    )
    rounds: int = Field(500, ge=1, le=20000)
    hot_ids: list[int] = Field(default_factory=lambda: [1, 2, 3, 4, 5])
    hot_fraction: float = Field(0.75, ge=0.0, le=1.0)
    sleep_ms: int = Field(0, ge=0, le=5000)
    seed: int | None = None


@app.get("/")
def serve_ui():
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/simulate/cold_start")
def cold_start(body: ColdStartBody = ColdStartBody()):
    return cold_start_after_idle(idle_seconds=body.idle_seconds)


@app.post("/preload/predictive")
def preload_predictive(k: int = 20):
    items = predict_top_k(k=k, window_minutes=120)
    n = preload_items(items)
    return {"predicted_items": len(items), "loaded_products": n}


@app.get("/product/{product_id}")
def product(product_id: int):
    r = get_product(product_id, log=True)
    return {"id": product_id, "source": r.source, "latency_ms": r.latency_ms, "row": r.row}


@app.post("/benchmark/run")
def benchmark_run(body: BenchmarkRunBody = BenchmarkRunBody()):
    """Run none vs static vs predictive comparison; JSON for tables and charts."""
    summaries = run_strategy_comparison(
        trials=body.trials,
        burst=body.burst,
        hot_ids=body.hot_ids,
        k=body.k,
        static_start_id=body.static_start_id,
        idle_seconds=body.idle_seconds,
        seed=body.seed,
    )
    return summaries_to_json(summaries)


@app.post("/workload/generate")
def workload_generate(body: WorkloadGenerateBody = WorkloadGenerateBody()):
    """Generate product-read workload and append rows to access_log."""
    if body.profile:
        profile_map = {
            "burst_hot": WorkloadProfile.burst_hot(),
            "mixed_catalog": WorkloadProfile.mixed_catalog(),
        }
        if body.profile not in profile_map:
            return {
                "ok": False,
                "error": f"Unknown profile {body.profile!r}. Use burst_hot or mixed_catalog.",
            }
        p = profile_map[body.profile]
        rounds = body.rounds if body.rounds != 500 else p.rounds
        hot_ids = body.hot_ids if body.hot_ids != [1, 2, 3, 4, 5] else list(p.hot_ids)
        hot_fraction = body.hot_fraction if body.hot_fraction != 0.75 else p.hot_fraction
        sleep_ms = body.sleep_ms if body.sleep_ms else p.sleep_ms_between_reads
    else:
        rounds = body.rounds
        hot_ids = body.hot_ids
        hot_fraction = body.hot_fraction
        sleep_ms = body.sleep_ms

    summary = run_product_read_workload(
        rounds=rounds,
        hot_ids=hot_ids,
        hot_fraction=hot_fraction,
        seed=body.seed,
        sleep_ms_between_reads=sleep_ms,
        log=True,
    )
    return {"ok": True, "profile": body.profile or "custom", **summary}


_ASSETS_DIR = STATIC_DIR / "assets"
if _ASSETS_DIR.is_dir():
    app.mount("/assets", StaticFiles(directory=str(_ASSETS_DIR)), name="assets")
