"""Print the repositories to sync as a JSON list.

    python scripts/targets.py                 # every repository in repos.yml
    python scripts/targets.py "shell-fem, 1d-fem"
    python scripts/targets.py --private reference-blades   # prints true or false

Names not in repos.yml are dropped with a warning on stderr.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def _repos() -> dict:
    return yaml.safe_load((ROOT / "repos.yml").read_text())["repos"]


def is_private(name: str) -> bool:
    """True when repos.yml marks the repository private (it holds sensitive data)."""
    return bool((_repos().get(name) or {}).get("private"))


def targets(want: str) -> list[str]:
    known = list(_repos())
    asked = [w.strip() for w in want.split(",") if w.strip()]
    if not asked:
        return known
    for name in asked:
        if name not in known:
            print(f"::warning::{name} is not in repos.yml; skipped", file=sys.stderr)
    return [name for name in asked if name in known]


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--private":
        print("true" if is_private(sys.argv[2]) else "false")
    else:
        print(json.dumps(targets(sys.argv[1] if len(sys.argv) > 1 else "")))
