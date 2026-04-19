#!/usr/bin/env python3
"""Phase 2: summarize access_log (top entities, tags) for validation and reports."""

import importlib.util
import sys
from pathlib import Path

_scripts = Path(__file__).resolve().parent
_root = _scripts.parent
_spec = importlib.util.spec_from_file_location("_ensure_venv", _scripts / "_ensure_venv.py")
_ensure = importlib.util.module_from_spec(_spec)
assert _spec.loader
_spec.loader.exec_module(_ensure)
_ensure.rerun_if_needed()

sys.path.insert(0, str(_root))

import argparse

from src.db import connection


def main() -> None:
    ap = argparse.ArgumentParser(description="Inspect workload rows in access_log")
    ap.add_argument("--window-minutes", type=int, default=0, help="0 = all time")
    ap.add_argument("--top", type=int, default=15)
    args = ap.parse_args()

    where = ""
    params: list = []
    if args.window_minutes > 0:
        where = "WHERE ts >= NOW() - (%s * INTERVAL '1 minute')"
        params.append(args.window_minutes)

    with connection() as conn:
        total = conn.execute(f"SELECT COUNT(*) AS c FROM access_log {where}", params).fetchone()["c"]
        by_tag = conn.execute(
            f"""
            SELECT query_tag, COUNT(*) AS c
            FROM access_log {where}
            GROUP BY query_tag
            ORDER BY c DESC
            """,
            params,
        ).fetchall()
        top_entities = conn.execute(
            f"""
            SELECT table_name, entity_id, COUNT(*) AS c
            FROM access_log {where}
            GROUP BY table_name, entity_id
            ORDER BY c DESC
            LIMIT %s
            """,
            [*params, args.top],
        ).fetchall()

    win = f"last {args.window_minutes} min" if args.window_minutes else "all time"
    print(f"access_log rows ({win}): {total}\n")
    print("By query_tag:")
    for r in by_tag:
        print(f"  {r['query_tag']!s:16} {r['c']}")
    print(f"\nTop {args.top} (table_name, entity_id) by volume:")
    for r in top_entities:
        print(f"  {r['table_name']!s:12} id={r['entity_id']!s:4}  count={r['c']}")


if __name__ == "__main__":
    main()
