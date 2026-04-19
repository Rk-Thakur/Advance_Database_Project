#!/usr/bin/env python3
"""Phase 1: verify PostgreSQL and Redis from host machine."""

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

from psycopg import OperationalError as PsycopgOperationalError
from redis.exceptions import ConnectionError as RedisConnectionError

from src.config import POSTGRES_DB
from src.db import connection
from src.redis_client import get_redis

_DOCKER_HINT = """
PostgreSQL/Redis are not reachable (connection refused).

Fix:
  1. Start Docker Desktop and wait until it says "Docker Desktop is running".
  2. From the project folder run:
       cd /path/to/Advance_Database_Project
       docker compose up -d
  3. Wait ~10–30s for first-time image pull, then run this script again.
""".strip()


def main() -> None:
    try:
        with connection() as conn:
            n = conn.execute("SELECT COUNT(*) AS c FROM products").fetchone()["c"]
            print(f"PostgreSQL OK — database {POSTGRES_DB!r}, products.count = {n}")
    except PsycopgOperationalError as e:
        err = str(e).lower()
        if "connection refused" in err or "could not connect" in err:
            print(_DOCKER_HINT, file=sys.stderr)
            sys.exit(1)
        raise

    try:
        r = get_redis()
        r.set("healthcheck", "1", ex=10)
        assert r.get("healthcheck") == "1"
    except RedisConnectionError:
        print(_DOCKER_HINT, file=sys.stderr)
        sys.exit(1)
    print("Redis OK — read/write healthcheck passed")


if __name__ == "__main__":
    main()
