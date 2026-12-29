"""Render the shared files for one tool repository into a checkout of it.

    python scripts/render.py --repo implicit-geometry-kernel --target ../implicit-geometry-kernel
    python scripts/render.py --repo shell-fem --target /tmp/shell-fem --check
    python scripts/render.py --values ../orchestrator/.github/standard.yml --target ../orchestrator

A repository that is not listed in repos.yml (a private one) keeps the same
values in its own `.github/standard.yml`, with its `repo` name and `owner`
added, and renders from that file with --values
(standards/repo-profile.md#a-repository-not-in-reposyml).

Writes, relative to the target:

- every file under sync/common/ and sync/<profile>/ (profile wins), with a
  "synced" header and placeholders replaced. These are only the files GitHub
  must find in the repository itself: thin workflows that call the shared ones
  in .github/workflows/reusable-*.yml, issue forms and community files;
- the block of each file under sync/blocks/ between the guidelines markers of
  the target file (the file is created with only the block if it is missing);
- the line `@AGENTS.md` in CLAUDE.md, whose other text is the repository's own.

It deletes the paths in RETIRED: files earlier versions of the standard had
the repositories carry and whose content now lives in the guidelines
repository (the standard's pages, the shared labels; a repository's own label
file, whose values are now in repos.yml).

--check writes nothing and exits 1 when the target differs (a list of paths is
printed; a deleted path is printed with a leading "-").
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SYNC = ROOT / "sync"
# The standards are read in the guidelines repository; tool repositories link here.
GUIDE_URL = "https://github.com/{owner}/repository-guidelines/blob/main/standards"

# Files a private repository does not get: code scanning of a private
# repository needs GitHub Advanced Security, and the private-words scan guards
# public text only.
PUBLIC_ONLY = (
    Path(".github/workflows/codeql.yml"),
    Path(".github/workflows/private-words.yml"),
)

# Not written where `tests.own-workflow` is set: the repository keeps its own.
TESTS_WORKFLOW = Path(".github/workflows/tests.yml")

# Written only where `api` is set: the repository has taken up the public API
# check (standards/api-stability.md#checks).
API_WORKFLOW = Path(".github/workflows/api.yml")

# Paths earlier versions of the standard had each repository carry. A file or
# directory here is deleted from the target.
RETIRED = (
    Path("docs/conventions/standard"),
    Path(".github/repo.yml"),
    Path(".github/labels.base.yml"),
    Path(".github/labels.yml"),
)

BLOCK_RE = re.compile(
    r"<!-- guidelines:start[^>]*-->\n.*?<!-- guidelines:end -->\n?", re.DOTALL
)
PLACEHOLDER_RE = re.compile(r"@@([a-z_]+)@@")


# The check itself says which doors a repository has, for a run by hand too.
sys.path.insert(0, str(ROOT / "shared"))
from public_api import doors_of, siblings_of  # noqa: E402


def standard_version() -> str:
    """The standard's version: the first `## X.Y.Z` heading of CHANGELOG.md."""
    for line in (ROOT / "CHANGELOG.md").read_text().splitlines():
        m = re.match(r"^## \[?(\d+\.\d+\.\d+)\]?", line)
        if m:
            return m.group(1)
    raise SystemExit("CHANGELOG.md has no version heading")


# Files the shared workflows consist of. The callers pin the last commit that
# changed one of them, so a sync pull request follows only a real change.
SHARED_PATHS = (".github/workflows/reusable-*.yml", "shared/")


def workflows_sha() -> str:
    """The last commit that changed a shared workflow (needs the git history)."""
    out = subprocess.run(
        ["git", "log", "-1", "--format=%H", "--", *SHARED_PATHS],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout.strip()
    if not re.fullmatch(r"[0-9a-f]{40}", out):
        raise SystemExit("no commit changes the shared workflows; is this a shallow clone?")
    return out


STANDARDS = ROOT / "standards"
# A relative link to a standard page, as written in standards/*.md.
STANDARD_LINK_RE = re.compile(r"\]\(([a-z0-9-]+\.md(?:#[^)]*)?)\)")


def standard_section(page: str, heading: str, keep: re.Pattern[str]) -> str:
    """The lines of one section of a standard page that match `keep` (with
    their continuation lines), links made absolute with @@guide_url@@. The
    standard is the one home of the shared rules and checklist; the synced
    blocks are rendered from it."""
    lines = (STANDARDS / page).read_text().splitlines()
    try:
        start = lines.index(heading) + 1
    except ValueError:
        raise SystemExit(f"standards/{page} has no '{heading}' section") from None
    out: list[str] = []
    for line in lines[start:]:
        if line.startswith("## "):
            break
        if keep.match(line) or (out and line.startswith(" ") and line.strip()):
            out.append(line)
    if not out:
        raise SystemExit(f"standards/{page}: '{heading}' holds nothing to sync")
    return STANDARD_LINK_RE.sub(lambda m: f"](@@guide_url@@/{m.group(1)})", "\n".join(out))


def shared_rules() -> str:
    return standard_section("agents.md", "## Shared rules for every agent", re.compile(r"\d+\. "))


def shared_checklist() -> str:
    return standard_section("pull-requests.md", "## Checklist (shared part of the template)", re.compile(r"- \[ \] "))


def scopes(cfg: dict) -> dict[str, str]:
    """The repository's scopes, each with its area label's description. A
    scope is a commit scope and an `area:` label (standards/labels.md)."""
    value = cfg.get("scopes") or {}
    if not isinstance(value, dict):
        raise SystemExit("repos.yml: scopes is a mapping of scope to description")
    return value


def json_block(value: object, indent: int = 8) -> str:
    """`value` as JSON in a YAML literal block, one entry per line, for a
    workflow input placed at `indent` spaces."""
    if not value:
        return json.dumps(json.dumps(value))
    pad = " " * indent
    text = json.dumps(value, indent=2, ensure_ascii=False)
    return "|\n" + "\n".join(pad + line for line in text.splitlines())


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


# What Claude Code does not read an import from: fenced code, code spans, comments.
NOT_IMPORTS_RE = re.compile(r"^ *(`{3,}|~{3,}).*?^ *\1[^\n]*$|<!--.*?-->|`[^`\n]*`", re.DOTALL | re.MULTILINE)
IMPORT_RE = re.compile(r"(?<!\S)@(?:\./)?AGENTS\.md(?![\w/-]|\.\w)")


def with_import(existing: str | None) -> str:
    """CLAUDE.md with a line that imports AGENTS.md, its other text unchanged.
    Claude Code reads CLAUDE.md instead of AGENTS.md when both are there, and a
    link in it loads nothing."""
    if existing is None:
        return "# CLAUDE.md\n\n@AGENTS.md\n"
    if IMPORT_RE.search(NOT_IMPORTS_RE.sub("", existing)):
        return existing
    first, _, rest = existing.partition("\n")
    if first.startswith("# "):
        return f"{first}\n\n@AGENTS.md\n" + (f"\n{rest.lstrip(chr(10))}" if rest.strip() else "")
    return f"@AGENTS.md\n\n{existing}" if existing.strip() else "# CLAUDE.md\n\n@AGENTS.md\n"


def check_modes(private: bool) -> dict[str, str]:
    """How rules.yml reports each rule, from `checks` in repos.yml."""
    modes = load_repos()["checks"]
    if bad := {k: v for k, v in modes.items() if v not in ("warn", "block")}:
        raise SystemExit(f"repos.yml: a check is `warn` or `block`: {bad}")
    if private:
        modes = {**modes, "blade-results": "off"}  # it guards public files
    return {f"check_{name.replace('-', '_')}": mode for name, mode in modes.items()}


def downstream(repo: str) -> list[str]:
    """The repository and package names no tool may name: every repository in a
    higher layer and every orchestrator. Nothing is downstream of a repository
    that is not listed."""
    data = load_repos()
    if repo not in data["repos"]:
        return []
    layer = data["repos"][repo]["layer"]
    names = set(data.get("orchestrators", []))
    for name, cfg in data["repos"].items():
        if cfg["layer"] > layer:
            names |= {name, cfg.get("package") or name}
    return sorted(names)


@dataclass
class Plan:
    files: dict[Path, str]  # path relative to target -> full content
    retire: list[Path]  # paths relative to target to delete


def listed(repo: str) -> tuple[str, dict]:
    """The owner and values of a repository listed in repos.yml."""
    data = load_repos()
    if repo not in data["repos"]:
        raise SystemExit(f"{repo} is not in repos.yml")
    return data["owner"], data["repos"][repo]


def from_file(path: Path) -> tuple[str, str, dict]:
    """The name, owner and values of a repository not listed in repos.yml,
    from its own values file: a repos.yml entry plus `repo` and `owner`."""
    cfg = yaml.safe_load(path.read_text()) or {}
    for key in ("repo", "owner", "profile"):
        if not cfg.get(key):
            raise SystemExit(f"{path}: no '{key}'")
    if cfg["repo"] in load_repos()["repos"]:
        raise SystemExit(f"{cfg['repo']} is listed in repos.yml; render it with --repo")
    return cfg.pop("repo"), cfg.pop("owner"), cfg


def plan(repo: str, target: Path, owner: str | None = None, cfg: dict | None = None) -> Plan:
    """What to write into `target` for `repo`: its values from repos.yml, or
    `owner` and `cfg` for a repository that is not listed there."""
    if cfg is None:
        owner, cfg = listed(repo)
    assert owner is not None
    version = standard_version()
    plan_doc = cfg.get("plan-doc")
    tests = cfg.get("tests", {})
    values = {
        "repo": repo,
        "owner": owner,
        "std_version": version,
        "docs_url": f"https://{owner}.github.io/{repo}/"
        if cfg.get("docs-site")
        else f"https://github.com/{owner}/{repo}#readme",
        "guide_url": GUIDE_URL.format(owner=owner),
        "plan_doc_line": f"\nThis repository's plan doc is `{plan_doc}`.\n" if plan_doc else "",
        "scopes": " ".join(scopes(cfg)),
        # The label sync's inputs (reusable-label-sync.yml): JSON in a YAML
        # block, the scopes with their descriptions and the own labels.
        "areas": json_block(scopes(cfg)),
        "labels": json_block(cfg.get("labels", [])),
        "package": cfg.get("package", ""),
        "version_line": str(cfg.get("version-line", "")),
        # Where release.yml reads __version__; a package laid out as src/ itself
        # (package-dir) names its own file.
        "version_file": cfg.get("version-file", f"src/{cfg.get('package', '')}/__init__.py"),
        "stable": "true" if cfg.get("stable") else "false",
        "workflows_sha": workflows_sha(),
        # The shared test workflow's inputs (reusable-tests.yml).
        "python": json.dumps(cfg.get("python", [])),
        "gate_python": json.dumps(tests.get("gate-python", [])),
        "system_packages": " ".join(tests.get("system-packages", [])),
        "tests_setup": json.dumps(tests.get("setup", "")),
        "tests_install": json.dumps(tests.get("install", 'pip install -e ".[dev]"')),
        "coverage": "false" if tests.get("coverage") is False else "true",
        "core_install_skip": " ".join(tests.get("core-install-skip", [])),
        "dist": tests.get("dist", "worksteal"),
        "coverage_floor": str(tests.get("coverage-floor", 0)),
        # The public API check's inputs (reusable-api.yml).
        "api_doors": json.dumps(doors_of(cfg)) if cfg.get("package") else "[]",
        "api_siblings": json.dumps(siblings_of(cfg, load_repos()["repos"])),
        "examples_shards": str(tests.get("examples-shards", 1)),
        "test_shards": str(tests.get("test-shards", 1)),
        # The shared rule checks' inputs (reusable-rules.yml).
        **check_modes(bool(cfg.get("private"))),
        "downstream": json.dumps(downstream(repo)),
    }
    files: dict[Path, str] = {}
    # Rendered from the standard first, so their links' @@guide_url@@ is filled
    # in with the other placeholders.
    blocks = {"shared_rules": shared_rules(), "shared_checklist": shared_checklist()}

    for layer in ("common", cfg["profile"]):
        base = SYNC / layer
        if not base.is_dir():
            raise SystemExit(f"no sync/{layer}/ for profile {cfg['profile']}")
        for src in sorted(p for p in base.rglob("*") if p.is_file()):
            rel = src.relative_to(base)
            if cfg.get("private") and rel in PUBLIC_ONLY:
                files.pop(rel, None)
                continue
            if tests.get("own-workflow") and rel == TESTS_WORKFLOW:
                continue
            if "api" not in cfg and rel == API_WORKFLOW:
                continue
            files[rel] = with_header(rel, substitute(src.read_text(), values), version)

    for src in sorted(p for p in (SYNC / "blocks").rglob("*") if p.is_file()):
        rel = src.relative_to(SYNC / "blocks")
        dest = target / rel
        existing = dest.read_text() if dest.is_file() else None
        text = PLACEHOLDER_RE.sub(lambda m: blocks.get(m.group(1), m.group(0)), src.read_text())
        files[rel] = merge_block(existing, substitute(text, values), version)

    claude = target / "CLAUDE.md"
    files[Path("CLAUDE.md")] = with_import(claude.read_text() if claude.is_file() else None)

    gone = RETIRED + (PUBLIC_ONLY if cfg.get("private") else ())
    retire = [rel for rel in gone if (target / rel).exists()]
    return Plan(files, retire)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    source = ap.add_mutually_exclusive_group(required=True)
    source.add_argument("--repo", help="a repository listed in repos.yml")
    source.add_argument("--values", type=Path, help="the values file of a repository not listed there")
    ap.add_argument("--target", required=True, type=Path)
    ap.add_argument("--check", action="store_true", help="report differences, write nothing")
    args = ap.parse_args(argv)

    if args.values:
        repo, owner, cfg = from_file(args.values)
        result = plan(repo, args.target, owner, cfg)
    else:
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

    for rel in result.retire:
        changed.append(Path(f"-{rel}"))
        if not args.check:
            dest = args.target / rel
            shutil.rmtree(dest) if dest.is_dir() else dest.unlink()

    for rel in changed:
        print(rel)
    if args.check:
        return 1 if changed else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
