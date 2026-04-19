"""Phase 3: model an idle window, then cold start (cache drop).

Serverless-style databases often go idle; this prototype represents that gap with an
optional sleep, then clears the Redis warm layer the same way a cold cache would.
"""

from __future__ import annotations

import time

from .cold_start import simulate_cold_start, warm_key_count


def simulate_idle_period(idle_seconds: float) -> None:
    """No traffic for ``idle_seconds`` (wall-clock wait for demos / scripted runs)."""
    if idle_seconds > 0:
        time.sleep(idle_seconds)


def cold_start_after_idle(*, idle_seconds: float = 0.0) -> dict:
    """
    Wait ``idle_seconds`` (if > 0), then drop warm Redis keys.

    Returns a small dict suitable for logs and API JSON.
    """
    simulate_idle_period(idle_seconds)
    before = warm_key_count()
    deleted = simulate_cold_start()
    return {
        "idle_seconds": idle_seconds,
        "warm_keys_before_delete": before,
        "deleted_keys": deleted,
    }
