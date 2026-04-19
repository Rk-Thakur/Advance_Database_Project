"""Record table/entity touches for predictor input."""

from __future__ import annotations

from .db import connection


def log_access(table_name: str, entity_id: int, query_tag: str = "read") -> None:
    with connection() as conn:
        conn.execute(
            """
            INSERT INTO access_log (table_name, entity_id, query_tag)
            VALUES (%s, %s, %s)
            """,
            (table_name, entity_id, query_tag),
        )
        conn.commit()
