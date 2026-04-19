#!/usr/bin/env bash
set -euo pipefail

python - <<'PY'
import os
import socket
import time
import sys


def wait_for_port(host: str, port: int, name: str, timeout_s: int = 90) -> None:
    start = time.time()
    while True:
        try:
            with socket.create_connection((host, port), timeout=2):
                print(f"[entrypoint] {name} is reachable at {host}:{port}")
                return
        except OSError:
            if time.time() - start > timeout_s:
                print(
                    f"[entrypoint] timed out waiting for {name} at {host}:{port}",
                    file=sys.stderr,
                )
                sys.exit(1)
            time.sleep(1)


pg_host = os.getenv("POSTGRES_HOST", "postgres")
pg_port = int(os.getenv("POSTGRES_PORT", "5432"))
redis_host = os.getenv("REDIS_HOST", "redis")
redis_port = int(os.getenv("REDIS_PORT", "6379"))

wait_for_port(pg_host, pg_port, "postgres")
wait_for_port(redis_host, redis_port, "redis")
PY

exec uvicorn api.main:app --host 0.0.0.0 --port 8000 --app-dir /app
