#!/usr/bin/env python3
"""Phase 6: compare no / static / predictive preload after simulated cold start."""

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

from src.benchmark_lib import run_strategy_comparison


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=30)
    ap.add_argument("--burst", type=int, default=40)
    ap.add_argument("--hot-ids", type=str, default="1,2,3,4,5")
    ap.add_argument("--k", type=int, default=20)
    ap.add_argument(
        "--static-start-id",
        type=int,
        default=150,
        help="Static baseline preloads products [start, start+k) — default misses hot ids 1–5",
    )
    ap.add_argument("--plot", type=str, default="", help="Optional path to save PNG (matplotlib)")
    ap.add_argument(
        "--idle-seconds",
        type=float,
        default=0.0,
        help="Phase 3: wall-clock idle before each simulated cold start (0 = no wait)",
    )
    ap.add_argument("--seed", type=int, default=None)
    args = ap.parse_args()
    hot = [int(x.strip()) for x in args.hot_ids.split(",") if x.strip()]

    summaries = run_strategy_comparison(
        trials=args.trials,
        burst=args.burst,
        hot_ids=hot,
        k=args.k,
        static_start_id=args.static_start_id,
        idle_seconds=args.idle_seconds,
        seed=args.seed,
    )

    print("\n=== Benchmark (lower latency / higher redis hits is better for preload strategies) ===\n")
    for s in summaries:
        print(
            f"{s.strategy:12}  avg_latency_ms={s.avg_latency_ms:8.3f}  "
            f"redis_hit_rate={s.redis_hit_rate_pct:5.1f}%  avg_preloaded/run={s.avg_preloaded_per_run}"
        )

    if args.plot:
        try:
            import matplotlib.pyplot as plt
        except ImportError:
            print("matplotlib not installed; skip plot", file=sys.stderr)
            return
        Path(args.plot).parent.mkdir(parents=True, exist_ok=True)
        fig, ax = plt.subplots(figsize=(8, 4))
        labels = [m.strategy for m in summaries]
        avgs = [m.avg_latency_ms for m in summaries]
        ax.bar(labels, avgs, color=["#888", "#2a7", "#27a"])
        ax.set_ylabel("Avg latency (ms)")
        ax.set_title("Cold-start burst: avg latency by preload strategy")
        fig.tight_layout()
        fig.savefig(args.plot, dpi=150)
        print(f"\nWrote plot: {args.plot}")


if __name__ == "__main__":
    main()
