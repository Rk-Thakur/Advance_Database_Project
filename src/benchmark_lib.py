"""Shared benchmark logic for CLI scripts and the FastAPI /benchmark/run endpoint."""

from __future__ import annotations

import random
from dataclasses import dataclass

from .data_access import get_product
from .idle_simulator import cold_start_after_idle
from .predictor import predict_top_k
from .preload import preload_items, static_preload_id_range


def measure_burst(product_ids: list[int]) -> tuple[list[float], int]:
    latencies: list[float] = []
    hits = 0
    for pid in product_ids:
        res = get_product(pid, log=False)
        latencies.append(res.latency_ms)
        if res.source == "redis":
            hits += 1
    return latencies, hits


@dataclass
class StrategySummary:
    strategy: str
    avg_latency_ms: float
    redis_hit_rate_pct: float
    avg_preloaded_per_run: int
    total_reads: int
    trial_avg_latency_ms: list[float]


def run_strategy_comparison(
    *,
    trials: int = 20,
    burst: int = 30,
    hot_ids: list[int] | None = None,
    k: int = 20,
    static_start_id: int = 150,
    idle_seconds: float = 0.0,
    seed: int | None = None,
) -> list[StrategySummary]:
    if hot_ids is None:
        hot_ids = [1, 2, 3, 4, 5]
    if seed is not None:
        random.seed(seed)

    summaries: list[StrategySummary] = []

    for strategy in ("none", "static", "predictive"):
        trial_latencies: list[float] = []
        trial_hits = 0
        total_preloaded = 0
        per_trial_avg: list[float] = []

        for _ in range(trials):
            cold_start_after_idle(idle_seconds=idle_seconds)
            preloaded = 0
            if strategy == "static":
                preloaded = static_preload_id_range(static_start_id, k)
            elif strategy == "predictive":
                items = predict_top_k(k=k, window_minutes=120)
                preloaded = preload_items(items)

            burst_ids = [random.choice(hot_ids) for _ in range(burst)]
            lat, hits = measure_burst(burst_ids)
            trial_latencies.extend(lat)
            trial_hits += hits
            total_preloaded += preloaded
            per_trial_avg.append(sum(lat) / len(lat) if lat else 0.0)

        total_reads = len(trial_latencies)
        avg_lat = sum(trial_latencies) / total_reads if total_reads else 0.0
        hit_pct = (trial_hits / total_reads * 100) if total_reads else 0.0
        summaries.append(
            StrategySummary(
                strategy=strategy,
                avg_latency_ms=avg_lat,
                redis_hit_rate_pct=hit_pct,
                avg_preloaded_per_run=total_preloaded // max(trials, 1),
                total_reads=total_reads,
                trial_avg_latency_ms=per_trial_avg,
            )
        )

    return summaries


def summaries_to_json(summaries: list[StrategySummary]) -> dict:
    return {
        "strategies": [
            {
                "strategy": s.strategy,
                "avg_latency_ms": round(s.avg_latency_ms, 4),
                "redis_hit_rate_pct": round(s.redis_hit_rate_pct, 2),
                "avg_preloaded_per_run": s.avg_preloaded_per_run,
                "total_reads": s.total_reads,
            }
            for s in summaries
        ],
        "per_trial": {
            s.strategy: [round(x, 4) for x in s.trial_avg_latency_ms] for s in summaries
        },
    }
