"""Load predicted hot rows into Redis (narrow state: product rows as JSON)."""

from __future__ import annotations

import json

from . import config
from .db import connection
from .predictor import HotItem
from .redis_client import get_redis


def _cache_key(table: str, entity_id: int) -> str:
    return f"{config.CACHE_PREFIX}{table}:{entity_id}"


def preload_items(items: list[HotItem]) -> int:
    if not items:
        return 0
    r = get_redis()
    loaded = 0
    with connection() as conn:
        for it in items:
            if it.table_name != "products":
                continue
            row = conn.execute(
                "SELECT id, sku, name, price_cents FROM products WHERE id = %s",
                (it.entity_id,),
            ).fetchone()
            if row:
                r.set(_cache_key("products", it.entity_id), json.dumps(dict(row)))
                loaded += 1
    return loaded


def static_preload_id_range(start_id: int, k: int) -> int:
    """Load a fixed contiguous id range (baseline: may miss real hot set)."""
    items = [HotItem("products", start_id + i, 0.0) for i in range(k)]
    return preload_items(items)
