"""Frequency-based top-K prediction from access_log."""

from __future__ import annotations

from dataclasses import dataclass

from .db import connection


@dataclass(frozen=True)
class HotItem:
    table_name: str
    entity_id: int
    score: float


def predict_top_k(
    k: int = 20,
    window_minutes: int = 60,
) -> list[HotItem]:
    with connection() as conn:
        rows = conn.execute(
            """
            SELECT table_name, entity_id, COUNT(*)::float AS cnt
            FROM access_log
            WHERE ts >= NOW() - (%s * INTERVAL '1 minute')
            GROUP BY table_name, entity_id
            ORDER BY cnt DESC
            LIMIT %s
            """,
            (window_minutes, k),
        ).fetchall()
    return [HotItem(r["table_name"], int(r["entity_id"]), float(r["cnt"])) for r in rows]
