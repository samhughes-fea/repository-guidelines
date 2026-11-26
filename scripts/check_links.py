"""Fail when a relative Markdown link points at a file that does not exist."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")


def main() -> int:
    bad = []
    for md in sorted(ROOT.rglob("*.md")):
        if ".git" in md.parts or "node_modules" in md.parts:
            continue
        for m in LINK.finditer(md.read_text()):
            target = m.group(1)
            if re.match(r"^[a-z]+:", target):
                continue
            # Links in synced blocks are relative to the target repository.
            if md.is_relative_to(ROOT / "sync"):
                continue
            if not (md.parent / target).exists():
                bad.append(f"{md.relative_to(ROOT)}: {target}")
    print("\n".join(bad) or "all relative links resolve")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
