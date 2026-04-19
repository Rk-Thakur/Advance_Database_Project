"""Re-exec the caller with the project .venv interpreter when needed."""

from __future__ import annotations

import os
import sys
from pathlib import Path

# After one re-exec, always proceed (macOS can leave sys.prefix pointing at the base install
# even when running via .venv/bin/python with a script path — avoids an execv loop).
_REEXEC_FLAG = "ADVDB_IN_PROJECT_VENV"


def rerun_if_needed() -> None:
    """If .venv exists and dependencies are not available, re-exec once with .venv/bin/python."""
    if os.environ.get(_REEXEC_FLAG) == "1":
        return

    root = Path(__file__).resolve().parents[1]
    venv_root = (root / ".venv").resolve()
    if not venv_root.is_dir():
        return

    try:
        if os.path.samefile(sys.prefix, venv_root):
            return
    except OSError:
        if Path(sys.prefix).resolve() == venv_root.resolve():
            return

    for name in ("python3", "python"):
        vpy = (venv_root / "bin" / name).resolve()
        if vpy.is_file() and os.access(vpy, os.X_OK):
            env = {**os.environ, _REEXEC_FLAG: "1"}
            os.execve(str(vpy), [str(vpy), *sys.argv], env)
