#!/usr/bin/env python3
"""Phase 3: optional idle wait, then clear warm Redis keys (cold start)."""

import importlib.util
import json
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

from src.idle_simulator import cold_start_after_idle


def main() -> None:
    ap = argparse.ArgumentParser(description="Simulate idle period then serverless-style cold start (Redis warm key drop)")
    ap.add_argument(
        "--idle-seconds",
        type=float,
        default=0.0,
        help="Wall-clock seconds with no simulated traffic before clearing cache (0 = immediate cold start)",
    )
    ap.add_argument("--json", action="store_true", help="Print result as JSON")
    args = ap.parse_args()

    out = cold_start_after_idle(idle_seconds=args.idle_seconds)
    if args.json:
        print(json.dumps(out))
    else:
        if out["idle_seconds"] > 0:
            print(f"Idle window: {out['idle_seconds']} s")
        print(f"Warm keys before delete: {out['warm_keys_before_delete']}")
        print(f"Deleted keys: {out['deleted_keys']}")


if __name__ == "__main__":
    main()
