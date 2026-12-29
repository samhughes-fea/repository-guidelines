"""Find numbers for a published blade that do not say where they come from.

    python ../repository-guidelines/shared/blade_results.py .              # warn
    python ../repository-guidelines/shared/blade_results.py . --mode block # fail

A result computed from a private database's files stays private, for a published
design too (standards/data-and-security.md#private-data). No script can tell a
computed number from a published one, and a list of the private numbers, hashed
or not, would give them away. So this asks for the origin instead: where a
tracked file names a published reference design and gives numbers, it says, in
the same place,

    blade-numbers: published, <the source, with its table or figure>
    blade-numbers: public-inputs, <the public or synthetic inputs>

There is no word for "computed from a private database", because such a number
does not belong in a public file. A file that cannot hold a comment (JSON, CSV,
a figure) is listed in .github/blade-numbers.txt as `path | origin | source`,
where the path is a file, or `folder/*` for the files directly in a folder.

What counts as one place: in Markdown, the whole section when its heading, a
heading above it or the file's path names the design, otherwise the paragraph,
list item or table (a table also belongs to the paragraph before it); in Python, a
top-level statement with the comments above it; in any other file, the file. A
declaration is in the place itself or in the block just above it. A binary file
counts when its path names the design.

The report gives file and line, never the number. Reads only the standard library.
"""

from __future__ import annotations

import argparse
import ast
import re
import subprocess
import sys
import warnings
from collections.abc import Iterator
from pathlib import Path, PurePosixPath
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rule_report import MODES, Problem, report  # noqa: E402

LIST = ".github/blade-numbers.txt"
ORIGINS = ("published", "public-inputs")

# Reference designs known from the open literature. A name is here because it is
# published, and says nothing about what any database holds; a confidential
# design's name is the private-words check's business.
DESIGN = re.compile(
    r"(?<![a-z0-9])(?:"
    r"iea[\s_-]*(?:wind[\s_-]*)?(?:3\.4|10|15|22)(?:[\s_-]*(?:mw|megawatt))?"
    r"|(?:nrel[\s_-]*5|dtu[\s_-]*10)(?:[\s_-]*(?:mw|megawatt))?"
    r"|rm1|reference[\s_-]model[\s_-]1"
    r")(?![a-z0-9])",
    re.IGNORECASE,
)
DECLARED = re.compile(r"blade-numbers:[ \t]*(.*)")

# What looks like a number but is not a result.
NOT_RESULTS = re.compile(
    r"https?://\S+|\]\([^)]*\)|10\.\d{4,}/\S+"  # addresses, link targets, DOIs
    r"|\bv?\d+\.\d+\.\d+\S*|\bv\d+\.\d+\b|\bpython\s*3\.\d+"  # versions
    r"|\{[\w:]+\}`[^`]*`"  # MyST roles (citations, references)
    r"|\b\d+(?:\.\d+)+(?=[a-z]*\s+(?:section|chapter)\b)|(?:section|chapter|table|figure|fig\.|eq\.|§)\s*\d+(?:\.\d+)*",
    re.IGNORECASE,
)
UNITS = r"(?:%|(?:mm|cm|m|km|kg|t|hz|n|kn|mn|nm|knm|mnm|pa|kpa|mpa|gpa|kw|mw|deg|rpm|s)\b|°|\\%)"
PROSE_NUMBER = re.compile(rf"(?<![\w.#/-])[-−+]?\d+(?:\.\d+(?:e[-+]?\d+)?(?![\w.])|(?:\.\d+)?\s*{UNITS})", re.IGNORECASE)
DECIMAL = re.compile(r"(?<![\w.])\d+\.\d+(?:e[-+]?\d+)?(?![\w.])", re.IGNORECASE)

PROSE = {".md", ".markdown"}
SKIP = {".bib", ".lock"}


class Place(NamedTuple):
    line: int  # of the first line of `text`
    text: str
    above: str = ""  # the block just above, where a declaration may be


def is_number_line(line: str, code: bool) -> bool:
    line = NOT_RESULTS.sub(" ", DESIGN.sub(" ", line))
    if not code:
        return bool(PROSE_NUMBER.search(line))
    # Code is full of tolerances and plot sizes; a result has three digits or more.
    return any(len(re.sub(r"e.*|\D", "", m.group(), flags=re.I).lstrip("0")) >= 3 for m in DECIMAL.finditer(line))


def blocks(lines: list[str], start: int) -> Iterator[tuple[int, list[str]]]:
    """The paragraphs, list items and tables of a stretch of Markdown."""
    block: list[str] = []
    first = start
    for n, line in enumerate(lines, start):
        item = re.match(r"\s{0,3}(?:[-*+]|\d+[.)])\s", line)
        table = line.lstrip().startswith("|")
        in_table = bool(block) and block[-1].lstrip().startswith("|")
        if block and (not line.strip() or item or table != in_table):
            yield first, block
            block = []
        if line.strip():
            if not block:
                first = n
            block.append(line)
    if block:
        yield first, block


def markdown_places(text: str, named: bool) -> Iterator[Place]:
    """The places of a Markdown file that are about a published design."""
    sections: list[tuple[int, bool, list[str]]] = []
    above: list[tuple[int, bool]] = [(0, named)]  # heading level, names a design
    current: list[str] = []
    start, fence = 1, ""
    for n, line in enumerate(text.splitlines(), 1):
        if m := re.match(r"\s*(`{3,}|~{3,}|:{3,})", line):
            if m.group(1)[0] != ":":
                fence = "" if fence and line.strip().startswith(fence) else fence or m.group(1)
        heading = None if fence else re.match(r"(#{1,6})\s", line)
        if heading:
            sections.append((start, above[-1][1], current))
            level = len(heading.group(1))
            while len(above) > 1 and above[-1][0] >= level:
                above.pop()
            above.append((level, above[-1][1] or bool(DESIGN.search(line))))
            current, start = [], n
        current.append(line)
    sections.append((start, above[-1][1], current))
    for start, about, lines in sections:
        if about:
            yield Place(start, "\n".join(lines))
            continue
        before, before_named = "", False
        for first, block in blocks(lines, start):
            body = "\n".join(block)
            names = bool(DESIGN.search(body))
            if names or (before_named and body.lstrip().startswith("|")):
                yield Place(first, body, before)
            before, before_named = body, names


def python_places(text: str, named: bool) -> Iterator[Place]:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # the file's own lint is not this check's
            nodes = ast.parse(text).body
    except (SyntaxError, ValueError):
        nodes = []
    lines = text.splitlines()
    ends = [node.end_lineno or node.lineno for node in nodes]
    if not ends or ends[-1] < len(lines):
        ends.append(len(lines))
    first = 1
    for end in ends:
        body = "\n".join(lines[first - 1 : end])
        if named or DESIGN.search(body):
            yield Place(first, body)
        first = end + 1


def declaration(text: str) -> tuple[bool, str]:
    """Whether the text declares an origin, and what is wrong with the declaration."""
    m = DECLARED.search(text)
    if not m:
        return False, ""
    said = re.sub(r"\s*(?:-->|\*/|\"\"\"|''').*$", "", m.group(1))
    origin, _, source = said.partition(",")
    return True, origin_problem(origin.strip(), source.strip())


def origin_problem(origin: str, source: str) -> str:
    if origin not in ORIGINS:
        return f"the origin of a blade's numbers is {' or '.join(ORIGINS)}; a result computed from a private database's files is not published at all"
    if len(source) < 5:
        return "the origin of a blade's numbers names its source"
    return ""


def listed(root: Path, tracked: list[str]) -> tuple[set[str], list[Problem]]:
    """The files that LIST declares, and the problems in it."""
    path = root / LIST
    done: set[str] = set()
    problems = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines() if path.is_file() else [], 1):
        if not line.strip() or line.startswith("#"):
            continue
        parts = [p.strip() for p in line.split("|")]
        if len(parts) != 3:
            problems.append(Problem(LIST, n, "a line is `path | origin | source`"))
            continue
        name, origin, source = parts
        if name.endswith("/*"):
            files = {t for t in tracked if str(PurePosixPath(t).parent) == name[:-2]}
        else:
            files = {name} & set(tracked)
        wrong = origin_problem(origin, source) or ("" if files else "no tracked file has this path")
        if wrong:
            problems.append(Problem(LIST, n, wrong))
        else:
            done |= files
    return done, problems


def check(root: Path) -> list[Problem]:
    out = subprocess.run(["git", "ls-files", "-z"], cwd=root, check=True, capture_output=True).stdout
    tracked = [name.decode() for name in out.split(b"\0") if name]
    done, problems = listed(root, tracked)
    for name in tracked:
        path = root / name
        if name in done or name == LIST or path.suffix.lower() in SKIP or not path.is_file() or path.is_symlink():
            continue
        named = bool(DESIGN.search(name))
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            if named:
                problems.append(Problem(name, 1, f"a figure or data file of a published blade: list its origin in {LIST}"))
            continue
        code = path.suffix == ".py"
        if path.suffix.lower() in PROSE:
            places = markdown_places(text, named)
        elif code:
            places = python_places(text, named)
        else:
            places = iter([Place(1, text)] if named or DESIGN.search(text) else [])
        for place in places:
            number = next((n for n, line in enumerate(place.text.splitlines(), place.line) if is_number_line(line, code)), None)
            if number is None:
                continue
            declared, wrong = declaration(place.text)
            if not declared:
                declared, wrong = declaration(place.above)
            if not declared:
                wrong = "numbers for a published blade, and nothing here says where they come from (blade-numbers: ...)"
            if wrong:
                problems.append(Problem(name, number, wrong))
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("root", type=Path, nargs="?", default=Path("."))
    ap.add_argument("--mode", choices=MODES, default="warn")
    args = ap.parse_args(argv)
    return report("Results for published blades", check(args.root.resolve()), args.mode)


if __name__ == "__main__":
    sys.exit(main())
