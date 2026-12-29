"""Find a package that names a project downstream of it.

    python ../repository-guidelines/shared/downstream_names.py . --names '["shell-fem", "shell_fem"]'

A tool never names a consumer (standards/architecture.md#across-the-suite).
Downstream is every repository in a higher layer of repos.yml and every
orchestrator, by its repository and its package name; one in a lower or the same
layer is not. The sync works the names out for each repository. The check reads
src/ and tests/, as the shared agent rule says, but not the test that has to
list the packages it forbids. Reads only the standard library.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rule_report import MODES, Problem, report  # noqa: E402

READ = ("src", "tests")
EXEMPT = {"tests/test_import_boundary.py"}  # standards/architecture.md#inside-a-repository


def check(root: Path, names: Sequence[str]) -> list[Problem]:
    if not names:
        return []
    alternatives = "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True))
    word = re.compile(rf"(?<![\w-])(?:{alternatives})(?![\w-])", re.IGNORECASE)
    out = subprocess.run(["git", "ls-files", "-z", "--", *READ], cwd=root, check=True, capture_output=True).stdout
    problems = []
    for name in (raw.decode() for raw in out.split(b"\0") if raw):
        path = root / name
        if name in EXEMPT or not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for n, line in enumerate(text.splitlines(), 1):
            if m := word.search(line):
                problems.append(Problem(name, n, f"names {m.group()}, which is downstream of this package"))
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("root", type=Path, nargs="?", default=Path("."))
    ap.add_argument("--names", type=json.loads, required=True, help="JSON list of the downstream names")
    ap.add_argument("--mode", choices=MODES, default="warn")
    args = ap.parse_args(argv)
    return report("Downstream names", check(args.root.resolve(), args.names), args.mode)


if __name__ == "__main__":
    sys.exit(main())
