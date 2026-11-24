"""Render the shared files for one tool repository into a checkout of it.

    python scripts/render.py --repo implicit-geometry-kernel --target ../implicit-geometry-kernel
    python scripts/render.py --repo shell-fem --target /tmp/shell-fem --check

Writes, relative to the target:

- every file under sync/common/ and sync/<profile>/ (profile wins), with a
  "synced" header and placeholders replaced;
- standards/*.md into docs/conventions/standard/;
- the block of each file under sync/blocks/ between the guidelines markers of
  the target file (the file is created with only the block if it is missing);
- .github/repo.yml from repos.yml, only if the target has none.

--check writes nothing and exits 1 when the target differs (a list of paths is
printed). Files the standard no longer ships are not deleted; the sync PR body
lists them for a person to remove.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SYNC = ROOT / "sync"
STANDARDS = ROOT / "standards"
STANDARD_DIR = Path("docs/conventions/standard")

BLOCK_RE = re.compile(
    r"<!-- guidelines:start[^>]*-->\n.*?<!-- guidelines:end -->\n?", re.DOTALL
)
PLACEHOLDER_RE = re.compile(r"@@([a-z_]+)@@")


def standard_version() -> str:
    """The standard's version: the first `## X.Y.Z` heading of CHANGELOG.md."""
    for line in (ROOT / "CHANGELOG.md").read_text().splitlines():
        m = re.match(r"^## \[?(\d+\.\d+\.\d+)\]?", line)
        if m:
            return m.group(1)
    raise SystemExit("CHANGELOG.md has no version heading")


def load_repos() -> dict:
    return yaml.safe_load((ROOT / "repos.yml").read_text())


def header(path: Path, version: str) -> str:
    note = f"Synced from the shared development standard {version}. Edit it there, not here."
    if path.suffix in {".yml", ".yaml"}:
        return f"# {note}\n"
    if path.suffix == ".md":
        return f"<!-- {note} -->\n"
    return ""


def substitute(text: str, values: dict[str, str]) -> str:
    def repl(m: re.Match[str]) -> str:
        key = m.group(1)
        if key not in values:
            raise KeyError(f"unknown placeholder @@{key}@@")
        return values[key]

    return PLACEHOLDER_RE.sub(repl, text)


def with_header(path: Path, body: str, version: str) -> str:
    head = header(path, version)
    # Keep a leading front matter line (issue forms start with "name:" and need
    # nothing before them except comments, so a comment header is fine).
    return head + body if head else body


def merge_block(existing: str | None, block: str, version: str) -> str:
    start = f"<!-- guidelines:start (shared development standard {version}; edit it there, not here) -->\n"
    wrapped = start + block.rstrip("\n") + "\n<!-- guidelines:end -->\n"
    if existing is None:
        return wrapped
    if BLOCK_RE.search(existing):
        return BLOCK_RE.sub(lambda _m: wrapped, existing, count=1)
    # No markers yet: put the block after the first heading, or at the top.
    lines = existing.splitlines(keepends=True)
    for i, line in enumerate(lines):
        if line.startswith("# "):
            return "".join(lines[: i + 1]) + "\n" + wrapped + "".join(lines[i + 1 :])
    return wrapped + "\n" + existing


@dataclass
class Plan:
    files: dict[Path, str]  # path relative to target -> full content


def plan(repo: str, target: Path) -> Plan:
    data = load_repos()
    if repo not in data["repos"]:
        raise SystemExit(f"{repo} is not in repos.yml")
    cfg = data["repos"][repo]
    owner = data["owner"]
    version = standard_version()
    values = {
        "repo": repo,
        "owner": owner,
        "std_version": version,
        "docs_url": f"https://{owner}.github.io/{repo}/"
        if cfg.get("docs-site")
        else f"https://github.com/{owner}/{repo}#readme",
    }
    files: dict[Path, str] = {}

    for layer in ("common", cfg["profile"]):
        base = SYNC / layer
        if not base.is_dir():
            raise SystemExit(f"no sync/{layer}/ for profile {cfg['profile']}")
        for src in sorted(p for p in base.rglob("*") if p.is_file()):
            rel = src.relative_to(base)
            files[rel] = with_header(rel, substitute(src.read_text(), values), version)

    for src in sorted(STANDARDS.glob("*.md")):
        rel = STANDARD_DIR / src.name
        files[rel] = with_header(rel, substitute(src.read_text(), values), version)

    for src in sorted(p for p in (SYNC / "blocks").rglob("*") if p.is_file()):
        rel = src.relative_to(SYNC / "blocks")
        dest = target / rel
        existing = dest.read_text() if dest.is_file() else None
        files[rel] = merge_block(existing, substitute(src.read_text(), values), version)

    repo_yml = Path(".github/repo.yml")
    if not (target / repo_yml).is_file():
        seed = {k: v for k, v in cfg.items()}
        files[repo_yml] = (
            "# This repository's values for the shared development standard\n"
            "# (docs/conventions/standard/repo-profile.md). Owned by this repository.\n"
            + yaml.safe_dump(seed, sort_keys=False, default_flow_style=None)
        )
    return Plan(files)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--repo", required=True)
    ap.add_argument("--target", required=True, type=Path)
    ap.add_argument("--check", action="store_true", help="report differences, write nothing")
    args = ap.parse_args(argv)

    result = plan(args.repo, args.target)
    changed = []
    for rel, content in sorted(result.files.items()):
        dest = args.target / rel
        if dest.is_file() and dest.read_text() == content:
            continue
        changed.append(rel)
        if not args.check:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(content)

    for rel in changed:
        print(rel)
    if args.check:
        return 1 if changed else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
