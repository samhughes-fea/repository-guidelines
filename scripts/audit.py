"""Check each tool repository's GitHub settings against the standard.

    GH_TOKEN=... python scripts/audit.py --out report.md

Reads repos.yml, asks the GitHub REST API about each repository, and writes a
Markdown report (one row per check that is not met). Exits 1 when anything
fails, 0 when every check passes. A check the token cannot see (for example
rulesets on a private repository without a paid plan) is reported as
"unknown", not as a failure.

It also checks each repository's Actions variables and secrets against the
workflows that read them, and the pins of sibling packages its CI installs
against the floors its pyproject.toml declares. The token needs Variables and
Secrets read for that (names only: GitHub never returns a secret's value).

Rules: standards/github-settings.md, standards/ci.md#workflow-hygiene.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import tomllib
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import yaml
from packaging.requirements import InvalidRequirement, Requirement
from packaging.utils import canonicalize_name
from packaging.version import InvalidVersion, Version

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from render import standard_version  # noqa: E402

API = "https://api.github.com"

# A bug log page's path (standards/documentation.md#bug-and-feature-logs); the
# shared pull request check's `bug-log` default is the same pattern.
BUG_LOG_RE = re.compile(r"^docs/(.*/)?[^/]*bug_log[^/]*(/[^/]+)?\.md$")
# A pull request body links its issue with a keyword (standards/workflow.md#1-issue);
# the same pattern as the `issue` job of reusable-pr-title.yml (tests keep them equal).
ISSUE_LINK_RE = re.compile(
    r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?|refs?|part of)\s*:?\s+(?:([\w.-]+/[\w.-]+)#|https://github\.com/([\w.-]+/[\w.-]+)/issues/|#)(\d+)\b",
    re.I,
)
# Pull requests merged before the issue check joined the standard are not counted.
ISSUE_RULE_SINCE = "2026-12-06"

# Getter: path -> (status, json). Injected so tests need no network.
Getter = Callable[[str], tuple[int, object]]


def http_getter(token: str) -> Getter:
    def get(path: str) -> tuple[int, object]:
        req = urllib.request.Request(
            API + path,
            headers={
                "Accept": "application/vnd.github+json",
                "Authorization": f"Bearer {token}",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "standard-audit",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.status, json.loads(resp.read() or b"null")
        except urllib.error.HTTPError as err:
            return err.code, None

    return get


@dataclass
class Result:
    repo: str
    check: str
    status: str  # "ok" | "fail" | "unknown"
    detail: str = ""


REPO_SETTINGS = {
    "has_wiki": (False, "Wiki off"),
    "allow_squash_merge": (True, "Squash merging allowed"),
    "allow_merge_commit": (False, "Merge commits off"),
    "allow_rebase_merge": (False, "Rebase merging off"),
    "delete_branch_on_merge": (True, "Delete head branches on merge"),
    "allow_auto_merge": (True, "Auto-merge allowed"),
    "squash_merge_commit_title": ("PR_TITLE", "Squash commit title is the PR title"),
    "squash_merge_commit_message": ("PR_BODY", "Squash commit message is the PR body"),
}


def audit_repo(get: Getter, owner: str, name: str, cfg: dict, version: str) -> list[Result]:
    out: list[Result] = []
    status, repo = get(f"/repos/{owner}/{name}")
    if status != 200 or not isinstance(repo, dict):
        return [Result(name, "Repository readable", "unknown", f"HTTP {status}")]

    for key, (want, label) in REPO_SETTINGS.items():
        have = repo.get(key)
        if have is None:
            out.append(Result(name, label, "unknown", "not visible to the token"))
        else:
            out.append(Result(name, label, "ok" if have == want else "fail", f"is {have!r}"))

    sa = repo.get("security_and_analysis") or {}
    for key, label in (
        ("secret_scanning", "Secret scanning"),
        ("secret_scanning_push_protection", "Push protection"),
    ):
        state = (sa.get(key) or {}).get("status")
        if state is None:
            out.append(Result(name, label, "unknown", "not visible or not available"))
        else:
            out.append(Result(name, label, "ok" if state == "enabled" else "fail", state))

    status, pvr = get(f"/repos/{owner}/{name}/private-vulnerability-reporting")
    if status == 200 and isinstance(pvr, dict):
        out.append(Result(name, "Private vulnerability reporting", "ok" if pvr.get("enabled") else "fail"))
    else:
        out.append(Result(name, "Private vulnerability reporting", "unknown", f"HTTP {status}"))

    out.extend(audit_rulesets(get, owner, name))

    if cfg.get("docs-site"):
        status, pages = get(f"/repos/{owner}/{name}/pages")
        if status == 200 and isinstance(pages, dict):
            ok = pages.get("build_type") == "workflow"
            out.append(Result(name, "Pages built by Actions", "ok" if ok else "fail", str(pages.get("build_type"))))
        else:
            out.append(Result(name, "Pages built by Actions", "fail", f"HTTP {status}: Pages not set up"))

    out.append(audit_bug_log(get, owner, name))
    out.append(audit_issue_links(get, owner, name))

    # Every synced file starts with a header naming the standard's version.
    status, readme = get(f"/repos/{owner}/{name}/contents/.github/workflows/pr-title.yml")
    if status == 200 and isinstance(readme, dict) and readme.get("content"):
        first = base64.b64decode(readme["content"]).decode().splitlines()[0]
        ok = f"standard {version}." in first
        out.append(Result(name, f"Synced standard is {version}", "ok" if ok else "fail", first.strip("<!-># ")))
    else:
        out.append(Result(name, f"Synced standard is {version}", "fail", "not synced yet"))
    return out


# `vars.NAME` and `secrets.NAME` in a workflow; GITHUB_TOKEN is GitHub's own.
REF = re.compile(r"\b(vars|secrets)\.([A-Za-z_][A-Za-z0-9_]*)")
# `package @ git+https://github.com/owner/repo[.git]@ref` in a setup line,
# requirements file or variable value. A pin that appears in a variable is a
# failure whatever its ref.
PIN = re.compile(
    r"([A-Za-z0-9][A-Za-z0-9._-]*)\s*@\s*git\+https://github\.com/[^/\s]+/[^@\s\"']+?(?:\.git)?@([A-Za-z0-9._-]+)"
)
REQUIREMENTS = re.compile(r"-r\s+(?:consumer/)?(requirements/[A-Za-z0-9_.-]+\.txt)")


def file_text(get: Getter, owner: str, name: str, path: str) -> str | None:
    status, body = get(f"/repos/{owner}/{name}/contents/{path}")
    if status == 200 and isinstance(body, dict) and body.get("content"):
        return base64.b64decode(body["content"]).decode()
    return None


def workflow_texts(get: Getter, owner: str, name: str) -> dict[str, str] | None:
    status, listing = get(f"/repos/{owner}/{name}/contents/.github/workflows")
    if status != 200 or not isinstance(listing, list):
        return None
    out = {}
    for item in listing:
        path = item.get("path", "")
        if path.endswith((".yml", ".yaml")):
            text = file_text(get, owner, name, path)
            if text is not None:
                out[path] = text
    return out


def references(texts: dict[str, str]) -> tuple[set[str], set[str]]:
    """Variables and repository secrets the workflows read.

    A secret a reusable workflow declares under `on.workflow_call.secrets` is its
    caller's to pass, not a repository secret, so it is left out.
    """
    variables: set[str] = set()
    secrets: set[str] = set()
    for text in texts.values():
        declared: set[str] = set()
        try:
            doc = yaml.safe_load(text) or {}
            on = doc.get("on", doc.get(True)) if isinstance(doc, dict) else None
            call = on.get("workflow_call") if isinstance(on, dict) else None
            if isinstance(call, dict) and isinstance(call.get("secrets"), dict):
                declared = set(call["secrets"])
        except yaml.YAMLError:
            pass
        for kind, ref in REF.findall(text):
            if kind == "vars":
                variables.add(ref)
            elif ref != "GITHUB_TOKEN" and ref not in declared:
                secrets.add(ref)
    return variables, secrets


def is_list(value: str) -> bool:
    """A JSON list or object: configuration that belongs in a committed file."""
    try:
        return isinstance(json.loads(value), (list, dict))
    except ValueError:
        return False


def listed(get: Getter, path: str, key: str) -> list[dict] | None:
    status, body = get(f"{path}?per_page=100")
    if status == 200 and isinstance(body, dict) and isinstance(body.get(key), list):
        return body[key]
    return None


def audit_actions(
    get: Getter, owner: str, name: str, texts: dict[str, str] | None
) -> tuple[list[Result], dict[str, str]]:
    """Variables and secrets: each one read by a workflow, and no pin in a variable.

    Returns the results and the variables' values, for the pin check.
    """
    labels = ("Actions variables all read", "Actions secrets all read", "No pins or lists in variables")
    if texts is None:
        return [Result(name, label, "unknown", "workflows not readable") for label in labels], {}
    used_vars, used_secrets = references(texts)
    out: list[Result] = []
    variables = listed(get, f"/repos/{owner}/{name}/actions/variables", "variables")
    values: dict[str, str] = {}
    if variables is None:
        out.append(Result(name, labels[0], "unknown", "needs Variables read on the token"))
        out.append(Result(name, labels[2], "unknown", "needs Variables read on the token"))
    else:
        values = {v["name"]: str(v.get("value", "")) for v in variables}
        unused = sorted(set(values) - used_vars)
        out.append(Result(name, labels[0], "fail" if unused else "ok",
                          f"no workflow reads {', '.join(unused)}" if unused else ""))
        pinned = sorted(n for n, v in values.items() if PIN.search(v) or is_list(v))
        out.append(Result(name, labels[2], "fail" if pinned else "ok",
                          f"{', '.join(pinned)} holds pins or a list; commit it as a file "
                          "(requirements/*.txt, or a list such as .github/consumers.json)"
                          if pinned else ""))
    secrets = listed(get, f"/repos/{owner}/{name}/actions/secrets", "secrets")
    if secrets is None:
        out.append(Result(name, labels[1], "unknown", "needs Secrets read on the token"))
    else:
        unused = sorted({s["name"] for s in secrets} - used_secrets)
        out.append(Result(name, labels[1], "fail" if unused else "ok",
                          f"no workflow reads {', '.join(unused)}; delete it" if unused else ""))
    return out, values


def floors(get: Getter, owner: str, name: str, cache: dict[str, dict | None]) -> dict | None:
    """The repository's declared requirements by package name, from pyproject.toml."""
    if name not in cache:
        text = file_text(get, owner, name, "pyproject.toml")
        if text is None:
            cache[name] = None
        else:
            project = tomllib.loads(text).get("project", {})
            lines = list(project.get("dependencies", []))
            for extra in (project.get("optional-dependencies") or {}).values():
                lines += extra
            reqs = {}
            for line in lines:
                try:
                    req = Requirement(line)
                except InvalidRequirement:
                    continue
                if req.specifier:
                    reqs.setdefault(canonicalize_name(req.name), req.specifier)
            cache[name] = reqs
    return cache[name]


def pins_in(text: str) -> list[tuple[str, str]]:
    return [(canonicalize_name(pkg), ref) for pkg, ref in PIN.findall(text)]


def expand(get: Getter, owner: str, repo: str, text: str) -> str:
    """The text plus every `-r requirements/x.txt` file it names, read from `repo`."""
    parts = [text]
    for path in REQUIREMENTS.findall(text):
        parts.append(file_text(get, owner, repo, path) or "")
    return "\n".join(parts)


def audit_pins(
    get: Getter, owner: str, name: str, cfg: dict, texts: dict[str, str] | None,
    variables: dict[str, str], cache: dict[str, dict | None],
) -> Result:
    """Each sibling pinned at a release meets the floor its consumer declares.

    Pins come from the repository's `tests` values in repos.yml, its workflows,
    the requirements files those name, and its variables; a variable that is a
    JSON list of {"repo", "setup"} entries (a consumer check) is read against
    each entry's repository. A pin at a commit or branch is not compared.
    """
    label = "Suite pins meet declared requirements"
    sources: list[tuple[str, str, str]] = []  # (where, consumer repository, text)
    tests = cfg.get("tests") or {}
    sources.append(("repos.yml", name, " ".join(str(tests.get(k, "")) for k in ("setup", "install"))))
    for path, text in (texts or {}).items():
        sources.append((path, name, text))
    for var, value in variables.items():
        try:
            entries = json.loads(value)
        except ValueError:
            entries = None
        if isinstance(entries, list) and all(isinstance(e, dict) and "repo" in e for e in entries):
            for e in entries:
                repo = str(e["repo"]).split("/")[-1]
                sources.append((f"variable {var} ({e.get('name', repo)})", repo, str(e.get("setup", ""))))
        else:
            sources.append((f"variable {var}", name, value))
    bad: list[str] = []
    checked = 0
    for where, repo, text in sources:
        reqs = floors(get, owner, repo, cache)
        if reqs is None:
            continue
        for pkg, ref in pins_in(expand(get, owner, repo, text)):
            spec = reqs.get(pkg)
            m = re.fullmatch(r"v?(\d+(?:\.\d+)*)", ref)
            if spec is None or m is None:
                continue
            try:
                version = Version(m.group(1))
            except InvalidVersion:
                continue
            checked += 1
            if not spec.contains(version, prereleases=True):
                bad.append(f"{where} pins {pkg} {ref}; {repo} needs {pkg}{spec}")
    if bad:
        return Result(name, label, "fail", "; ".join(sorted(set(bad))))
    return Result(name, label, "ok", f"{checked} pins checked")


def audit_bug_log(get: Getter, owner: str, name: str) -> Result:
    """Whether the default branch holds a bug log page."""
    status, tree = get(f"/repos/{owner}/{name}/git/trees/HEAD?recursive=1")
    if status != 200 or not isinstance(tree, dict):
        return Result(name, "Bug log page in docs/", "unknown", f"HTTP {status}")
    pages = [e["path"] for e in tree.get("tree") or [] if e.get("type") == "blob" and BUG_LOG_RE.match(e["path"])]
    if pages:
        return Result(name, "Bug log page in docs/", "ok", ", ".join(pages))
    detail = "no docs/**/*bug_log*.md or docs/**/*bug_log*/*.md" + (" (tree truncated)" if tree.get("truncated") else "")
    return Result(name, "Bug log page in docs/", "fail", detail)


def links_an_issue(body: str) -> bool:
    """Whether a pull request body links an issue, comments and code blocks aside."""
    body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
    body = re.sub(r"```.*?(```|$)", "", body, flags=re.S)
    return bool(ISSUE_LINK_RE.search(body))


def audit_issue_links(get: Getter, owner: str, name: str) -> Result:
    """Whether the recently merged pull requests each link an issue."""
    check = "Merged pull requests link an issue"
    status, pulls = get(f"/repos/{owner}/{name}/pulls?state=closed&sort=updated&direction=desc&per_page=100")
    if status != 200 or not isinstance(pulls, list):
        return Result(name, check, "unknown", f"HTTP {status}")
    missing = [
        f"#{p['number']}"
        for p in pulls
        if (p.get("merged_at") or "") >= ISSUE_RULE_SINCE
        and (p.get("user") or {}).get("login") != "dependabot[bot]"
        and (p.get("head") or {}).get("ref") != "standard/sync"
        and not links_an_issue(p.get("body") or "")
    ]
    if missing:
        return Result(name, check, "fail", "no linked issue: " + ", ".join(sorted(missing, key=lambda x: int(x[1:]))))
    return Result(name, check, "ok")


def audit_rulesets(get: Getter, owner: str, name: str) -> list[Result]:
    status, listing = get(f"/repos/{owner}/{name}/rulesets")
    if status != 200 or not isinstance(listing, list):
        why = "needs a paid plan on a private repository" if status in (403, 404) else f"HTTP {status}"
        return [
            Result(name, "Branch ruleset on main", "unknown", why),
            Result(name, "Tag ruleset on v*", "unknown", why),
        ]
    branch = tag = False
    for item in listing:
        status, rs = get(f"/repos/{owner}/{name}/rulesets/{item['id']}")
        if status != 200 or not isinstance(rs, dict) or rs.get("enforcement") != "active":
            continue
        include = ((rs.get("conditions") or {}).get("ref_name") or {}).get("include") or []
        rules = {r.get("type") for r in rs.get("rules") or []}
        if rs.get("target") == "branch" and ({"~DEFAULT_BRANCH", "refs/heads/main"} & set(include)):
            branch = {"pull_request", "required_status_checks", "non_fast_forward", "deletion"} <= rules
        if rs.get("target") == "tag" and any(i in {"refs/tags/v*", "~ALL"} for i in include):
            tag = {"update", "deletion"} <= rules
    return [
        Result(name, "Branch ruleset on main", "ok" if branch else "fail",
               "" if branch else "needs PR, required checks, no force push, no deletion"),
        Result(name, "Tag ruleset on v*", "ok" if tag else "fail",
               "" if tag else "needs restrict updates and deletions"),
    ]


def report(results: list[Result], version: str) -> str:
    bad = [r for r in results if r.status != "ok"]
    lines = [f"# Repository settings audit (standard {version})", ""]
    repos = sorted({r.repo for r in results})
    lines += ["| Repository | Checks met | Failing | Unknown |", "|---|---|---|---|"]
    for repo in repos:
        rs = [r for r in results if r.repo == repo]
        lines.append(
            f"| {repo} | {sum(r.status == 'ok' for r in rs)} of {len(rs)} "
            f"| {sum(r.status == 'fail' for r in rs)} | {sum(r.status == 'unknown' for r in rs)} |"
        )
    lines.append("")
    if bad:
        lines += ["## To fix", "", "| Repository | Check | Status | Detail |", "|---|---|---|---|"]
        lines += [f"| {r.repo} | {r.check} | {r.status} | {r.detail} |" for r in bad]
    else:
        lines.append("Every check passes.")
    lines += ["", "Rules: `standards/github-settings.md` and `standards/ci.md` (workflow hygiene)."]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None, get: Getter | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, help="write the Markdown report here")
    args = ap.parse_args(argv)
    if get is None:
        token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
        if not token:
            raise SystemExit("set GH_TOKEN")
        get = http_getter(token)
    data = yaml.safe_load((ROOT / "repos.yml").read_text())
    version = standard_version()
    results: list[Result] = []
    cache: dict[str, dict | None] = {}
    for name, cfg in data["repos"].items():
        owner = data["owner"]
        results += audit_repo(get, owner, name, cfg, version)
        texts = workflow_texts(get, owner, name)
        actions, variables = audit_actions(get, owner, name, texts)
        results += actions
        results.append(audit_pins(get, owner, name, cfg, texts, variables, cache))
    text = report(results, version)
    if args.out:
        args.out.write_text(text)
    print(text)
    return 1 if any(r.status == "fail" for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
