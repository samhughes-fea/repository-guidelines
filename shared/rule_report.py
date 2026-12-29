"""How a rule check reports: a warning until every repository passes, then a failure.

A problem is a place (file and line) and what to do there. It never quotes the
line, so a run's public log repeats nothing that should not have been written.
"""

from __future__ import annotations

import os
from collections.abc import Sequence
from typing import NamedTuple

MODES = ("warn", "block")


class Problem(NamedTuple):
    path: str
    line: int
    text: str


def report(check: str, problems: Sequence[Problem], mode: str) -> int:
    """Print the problems, add them to the run summary, and give the exit status."""
    if mode not in MODES:
        raise SystemExit(f"mode is one of {', '.join(MODES)}, not {mode!r}")
    level = "error" if mode == "block" else "warning"
    for p in problems:
        print(f"::{level} file={p.path},line={p.line}::{p.path}:{p.line}: {p.text}")
    outcome = f"{len(problems)} problem(s)" if problems else "passes"
    if problems and mode == "warn":
        outcome += "; a warning for now, and a failure once every repository passes"
    print(f"{check}: {outcome}")
    if summary := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(summary, "a", encoding="utf-8") as f:
            f.write(f"### {check}: {outcome}\n\n")
            f.writelines(f"- `{p.path}:{p.line}`: {p.text}\n" for p in problems)
    return 1 if problems and mode == "block" else 0
