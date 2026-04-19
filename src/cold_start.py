"""Simulate serverless cold start by dropping warm cache keys."""

from __future__ import annotations

from . import config
from .redis_client import get_redis


def warm_key_count() -> int:
    """Number of Redis keys under the warm-cache prefix (for metrics / demos)."""
    r = get_redis()
    pattern = f"{config.CACHE_PREFIX}*"
    return sum(1 for _ in r.scan_iter(match=pattern))


def simulate_cold_start() -> int:
    """Delete all warm-cache keys; returns how many keys were removed."""
    r = get_redis()
    pattern = f"{config.CACHE_PREFIX}*"
    keys = list(r.scan_iter(match=pattern))
    if not keys:
        return 0
    return int(r.delete(*keys))
