"""Find new bug log entries that leave out a required field.

    python ../repository-guidelines/shared/bug_log_fields.py . --base origin/main

An entry is new when its ID is on no bug log page of the base commit. Its status
says which fields it needs (standards/documentation.md#bug-and-feature-logs):
any entry says what was found; a Fixed one also says how it was fixed and
verified; and one whose effect on results is not `none` also says why the tests
missed it, whether similar code has the fault and which check now catches it. When an entry is due is not checked
here, nor is its release, which is not known before the release is made.

A field is a bold label at the start of a line (`**Symptom.**`, `**Symptom:**`)
or a heading (`### Symptom`), with text after it. Reads only the standard library.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rule_report import MODES, Problem, report  # noqa: E402

# Kept equal to the table in standards/documentation.md by the tests.
FOUND = ("Symptom", "Evidence", "Affected versions", "Effect on results")
FIXED = ("Root cause", "Fix", "Verification")
WRONG_RESULT = ("Why the tests missed it", "Similar code", "Check that now catches it")

PAGES = r"^docs/(.*/)?[^/]*bug_log[^/]*(/[^/]+)?\.md$"  # as in reusable-pr-title.yml
ID = r"[A-Z]{1,5}-\d{3,}"
HEADING = re.compile(r"(#{1,6})\s+(.*?)\s*#*$")
ENTRY = re.compile(rf"\W*({ID})\b")
ROW = re.compile(rf"\|\s*\[?({ID})\b")
LABEL = re.compile(r"\s*(?:[-*]\s+)?\*\*([^*]+?)[.:]?\*\*[.:]?\s*(.*)")
ISSUE = re.compile(r"(?:#|/issues/|/pull/)(\d+)\b")


class Entry(NamedTuple):
    path: str
    line: int
    row: str  # its line in the index, if any
    body: list[str]  # the lines under its heading


def entries(path: str, text: str) -> dict[str, Entry]:
    lines = text.splitlines()
    found: dict[str, Entry] = {}
    for n, line in enumerate(lines, 1):
        if m := ROW.match(line):
            found.setdefault(m.group(1), Entry(path, n, line, []))
    for n, line in enumerate(lines, 1):
        heading = HEADING.match(line)
        m = heading and ENTRY.match(heading.group(2))
        if not heading or not m:
            continue
        level, body = len(heading.group(1)), []
        for later in lines[n:]:
            h = HEADING.match(later)
            if h and len(h.group(1)) <= level:
                break
            body.append(later)
        row = found[m.group(1)].row if m.group(1) in found else ""
        found[m.group(1)] = Entry(path, n, row, body)
    return found


def fields(body: list[str]) -> dict[str, str]:
    """Each field's text, by its name in lower case."""
    out: dict[str, str] = {}
    name = ""
    for line in body:
        heading, label = HEADING.match(line), LABEL.match(line)
        if heading:
            name, rest = heading.group(2), ""
        elif label:
            name, rest = label.group(1), label.group(2)
        else:
            rest = line
        name = name.strip().rstrip(".:").lower()
        out[name] = f"{out.get(name, '')} {rest}".strip()
    return out


def missing(entry: Entry) -> list[str]:
    has = fields(entry.body)
    fixed = re.match(r"\W*fixed\b", has.get("status", ""), re.I) or (
        not has.get("status") and re.search(r"\|\W*fixed\b", entry.row, re.I)
    )
    need = [*FOUND, *(FIXED if fixed else ())]
    effect = has.get("effect on results", "")
    if fixed and effect and not re.match(r"\W*none\b", effect, re.I):
        need += WRONG_RESULT
    out = [name for name in need if not has.get(name.lower())]
    numbers = set(ISSUE.findall(" ".join([entry.row, *entry.body])))
    if not numbers:
        out.append("the issue")
    if fixed and len(numbers) < 2:
        out.append("the pull request")
    return out


def pages(root: Path, commit: str | None) -> dict[str, str]:
    """The bug log pages of a commit, or of the working tree."""

    def git(*args: str) -> str:
        return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, encoding="utf-8").stdout

    names = git("ls-tree", "-rz", "--name-only", commit) if commit else git("ls-files", "-z")
    wanted = [n for n in names.split("\0") if re.search(PAGES, n)]
    if commit:
        return {n: git("show", f"{commit}:{n}") for n in wanted}
    return {n: (root / n).read_text(encoding="utf-8") for n in wanted if (root / n).is_file()}


def check(root: Path, base: str) -> list[Problem]:
    old = {i for path, text in pages(root, base).items() for i in entries(path, text)}
    problems = []
    for path, text in pages(root, None).items():
        for name, entry in entries(path, text).items():
            if name not in old and (gone := missing(entry)):
                problems.append(Problem(path, entry.line, f"new entry {name} leaves out: {', '.join(gone)}"))
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("root", type=Path, nargs="?", default=Path("."))
    ap.add_argument("--base", required=True, help="the commit whose entries are old")
    ap.add_argument("--mode", choices=MODES, default="warn")
    args = ap.parse_args(argv)
    return report("New bug log entries", check(args.root.resolve(), args.base), args.mode)


if __name__ == "__main__":
    sys.exit(main())
