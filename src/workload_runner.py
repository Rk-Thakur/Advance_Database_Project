"""Phase 2: drive synthetic workloads and populate access_log for downstream prediction."""

from __future__ import annotations

import random
import time
from dataclasses import dataclass
from typing import Callable

from .data_access import get_product


@dataclass(frozen=True)
class WorkloadProfile:
    """Named preset for reproducible experiments."""

    name: str
    rounds: int
    hot_ids: tuple[int, ...]
    hot_fraction: float
    sleep_ms_between_reads: int = 0

    @staticmethod
    def burst_hot() -> WorkloadProfile:
        """Mostly a small hot set — good for frequency-based prediction."""
        return WorkloadProfile(
            name="burst_hot",
            rounds=800,
            hot_ids=(1, 2, 3, 4, 5),
            hot_fraction=0.82,
        )

    @staticmethod
    def mixed_catalog() -> WorkloadProfile:
        """More uniform — harder for static preload; still has mild hot spots."""
        return WorkloadProfile(
            name="mixed_catalog",
            rounds=600,
            hot_ids=(10, 20, 30, 40, 50),
            hot_fraction=0.45,
        )


def run_product_read_workload(
    *,
    rounds: int,
    hot_ids: list[int],
    hot_fraction: float,
    product_id_range: tuple[int, int] = (1, 200),
    seed: int | None = None,
    sleep_ms_between_reads: int = 0,
    log: bool = True,
    progress_every: int = 0,
    on_round: Callable[[int, int], None] | None = None,
) -> dict:
    """
    Simulate ORM-style point lookups on products. Each read may log to access_log.

    Returns a small summary dict for CLI output.
    """
    if seed is not None:
        random.seed(seed)

    lo, hi = product_id_range
    hot_set = set(hot_ids)
    cold_pool = [i for i in range(lo, hi + 1) if i not in hot_set]
    if not cold_pool:
        raise ValueError("cold_pool empty: expand product_id_range or shrink hot_ids")

    redis_hits = 0
    db_hits = 0

    for i in range(rounds):
        if random.random() < hot_fraction:
            pid = random.choice(hot_ids)
        else:
            pid = random.choice(cold_pool)

        res = get_product(pid, log=log)
        if res.source == "redis":
            redis_hits += 1
        else:
            db_hits += 1

        if on_round:
            on_round(i + 1, rounds)

        if sleep_ms_between_reads > 0:
            time.sleep(sleep_ms_between_reads / 1000.0)

        if progress_every and (i + 1) % progress_every == 0:
            print(f"  … {i + 1}/{rounds} reads", flush=True)

    return {
        "rounds": rounds,
        "hot_ids": list(hot_ids),
        "hot_fraction": hot_fraction,
        "redis_hits": redis_hits,
        "db_hits": db_hits,
        "seed": seed,
    }


def run_profile(profile: WorkloadProfile, *, seed: int | None = None, log: bool = True) -> dict:
    return run_product_read_workload(
        rounds=profile.rounds,
        hot_ids=list(profile.hot_ids),
        hot_fraction=profile.hot_fraction,
        seed=seed,
        sleep_ms_between_reads=profile.sleep_ms_between_reads,
        log=log,
    )
