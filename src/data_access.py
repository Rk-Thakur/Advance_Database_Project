"""Simulated read path: Redis first, else PostgreSQL (+ optional access log)."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass

from . import config
from .db import connection
from .redis_client import get_redis
from .workload_logger import log_access


@dataclass
class ReadResult:
    row: dict | None
    latency_ms: float
    source: str  # "redis" | "postgres"


def get_product(product_id: int, log: bool = True) -> ReadResult:
    key = f"{config.CACHE_PREFIX}products:{product_id}"
    r = get_redis()
    t0 = time.perf_counter()
    raw = r.get(key)
    if raw is not None:
        elapsed = (time.perf_counter() - t0) * 1000
        if log:
            log_access("products", product_id, query_tag="read_redis")
        return ReadResult(json.loads(raw), elapsed, "redis")

    with connection() as conn:
        row = conn.execute(
            "SELECT id, sku, name, price_cents FROM products WHERE id = %s",
            (product_id,),
        ).fetchone()
    elapsed = (time.perf_counter() - t0) * 1000
    if log:
        log_access("products", product_id, query_tag="read_db")
    return ReadResult(row, elapsed, "postgres")
