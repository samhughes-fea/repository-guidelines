"""scripts/audit.py against a fake GitHub API."""

from __future__ import annotations

import base64
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import audit  # noqa: E402
from render import standard_version  # noqa: E402

GOOD_REPO = {
    "has_wiki": False,
    "allow_squash_merge": True,
    "allow_merge_commit": False,
    "allow_rebase_merge": False,
    "delete_branch_on_merge": True,
    "allow_auto_merge": True,
    "squash_merge_commit_title": "PR_TITLE",
    "squash_merge_commit_message": "PR_BODY",
    "security_and_analysis": {
        "secret_scanning": {"status": "enabled"},
        "secret_scanning_push_protection": {"status": "enabled"},
    },
}
BRANCH_RS = {
    "target": "branch",
    "enforcement": "active",
    "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"]}},
    "rules": [{"type": t} for t in ("pull_request", "required_status_checks", "non_fast_forward", "deletion")],
}
TAG_RS = {
    "target": "tag",
    "enforcement": "active",
    "conditions": {"ref_name": {"include": ["refs/tags/v*"]}},
    "rules": [{"type": "update"}, {"type": "deletion"}],
}


def fake(repo: dict, rulesets: bool = True, synced: bool = True):
    version = standard_version()
    head = f"<!-- Synced from the shared development standard {version}. Edit it there, not here. -->\n# x\n"

    def get(path: str):
        if path.endswith("/rulesets"):
            return (200, [{"id": 1}, {"id": 2}]) if rulesets else (403, None)
        if path.endswith("/rulesets/1"):
            return 200, BRANCH_RS
        if path.endswith("/rulesets/2"):
            return 200, TAG_RS
        if path.endswith("/private-vulnerability-reporting"):
            return 200, {"enabled": True}
        if path.endswith("/pages"):
            return 200, {"build_type": "workflow"}
        if path.endswith("/contents/docs/conventions/standard/README.md"):
            return (200, {"content": base64.b64encode(head.encode()).decode()}) if synced else (404, None)
        return 200, repo

    return get


def test_all_good() -> None:
    res = audit.audit_repo(fake(GOOD_REPO), "o", "r", {"docs-site": True}, standard_version())
    assert all(r.status == "ok" for r in res), [r for r in res if r.status != "ok"]


def test_drift_is_reported() -> None:
    repo = dict(GOOD_REPO, has_wiki=True, allow_merge_commit=True)
    res = audit.audit_repo(fake(repo, synced=False), "o", "r", {}, standard_version())
    failing = {r.check for r in res if r.status == "fail"}
    assert {"Wiki off", "Merge commits off", f"Synced standard is {standard_version()}"} <= failing


def test_rulesets_unavailable_is_unknown() -> None:
    res = audit.audit_repo(fake(GOOD_REPO, rulesets=False), "o", "r", {}, standard_version())
    rs = [r for r in res if "ruleset" in r.check]
    assert rs and all(r.status == "unknown" for r in rs)


def test_main_writes_report(tmp_path: Path) -> None:
    out = tmp_path / "report.md"
    code = audit.main(["--out", str(out)], get=fake(GOOD_REPO))
    assert code == 0
    assert "Every check passes." in out.read_text()


def test_private_repos_are_left_out(tmp_path: Path) -> None:
    import yaml

    private = [n for n, c in yaml.safe_load((ROOT / "repos.yml").read_text())["repos"].items() if c.get("private")]
    asked: list[str] = []
    good = fake(GOOD_REPO)

    def get(path: str):
        asked.append(path)
        return good(path)

    out = tmp_path / "report.md"
    audit.main(["--out", str(out)], get=get)
    text = out.read_text()
    for name in private:
        assert name not in text
        assert not any(f"/{name}" in p for p in asked)
    if private:
        assert f"{len(private)} private repositories are not audited here" in text
