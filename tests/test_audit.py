"""scripts/audit.py against a fake GitHub API."""

from __future__ import annotations

import base64
import json
import re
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


def fake(repo: dict, rulesets: bool = True, synced: bool = True, bug_log: bool = True, pulls: list | None = None):
    version = standard_version()
    head = f"# Synced from the shared development standard {version}. Edit it there, not here.\nname: x\n"

    def get(path: str):
        if path.endswith("/rulesets"):
            return (200, [{"id": 1}, {"id": 2}]) if rulesets else (403, None)
        if path.endswith("/rulesets/1"):
            return 200, BRANCH_RS
        if path.endswith("/rulesets/2"):
            return 200, TAG_RS
        if "/pulls?state=closed" in path:
            return 200, pulls if pulls is not None else [{"number": 1, "merged_at": "2027-01-01T00:00:00Z", "body": "Closes #2"}]
        if path.endswith("/private-vulnerability-reporting"):
            return 200, {"enabled": True}
        if path.endswith("/pages"):
            return 200, {"build_type": "workflow"}
        if path.endswith("/contents/.github/workflows"):
            return 200, []
        if "/actions/variables" in path:
            return 200, {"variables": []}
        if "/actions/secrets" in path:
            return 200, {"secrets": []}
        if path.endswith("/git/trees/HEAD?recursive=1"):
            page = "docs/d/D6_bug_log.md" if bug_log else "docs/d/D1_workflow.md"
            return 200, {"tree": [{"path": "docs/d", "type": "tree"}, {"path": page, "type": "blob"}]}
        if path.endswith("/contents/.github/workflows/pr-title.yml"):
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


WORKFLOW = """name: tests
on: push
jobs:
  t:
    if: ${{ vars.DOCS_PUBLISH != 'false' }}
    steps:
      - run: pip install -r requirements/suite.txt
        env:
          TOKEN: ${{ secrets.DEPLOY_TOKEN }}
          GH: ${{ secrets.GITHUB_TOKEN }}
"""
REUSABLE = """on:
  workflow_call:
    secrets:
      token:
        required: false
jobs:
  t:
    steps:
      - run: echo ${{ secrets.token }}
"""
PYPROJECT = '[project]\nname = "b"\ndependencies = ["numpy>=1.22", "lib-a>=0.5.0"]\n'


def b64(text: str) -> dict:
    return {"content": base64.b64encode(text.encode()).decode()}


def actions_fake(variables: dict[str, str], secrets: list[str], suite: str = "lib-a @ git+https://github.com/o/lib-a@v0.5.0\n"):
    files = {
        "/repos/o/b/contents/.github/workflows/tests.yml": WORKFLOW,
        "/repos/o/b/contents/.github/workflows/reusable.yml": REUSABLE,
        "/repos/o/b/contents/pyproject.toml": PYPROJECT,
        "/repos/o/b/contents/requirements/suite.txt": suite,
    }

    def get(path: str):
        if path == "/repos/o/b/contents/.github/workflows":
            return 200, [{"path": ".github/workflows/tests.yml"}, {"path": ".github/workflows/reusable.yml"}]
        if path in files:
            return 200, b64(files[path])
        if path.startswith("/repos/o/b/actions/variables"):
            return 200, {"variables": [{"name": k, "value": v} for k, v in variables.items()]}
        if path.startswith("/repos/o/b/actions/secrets"):
            return 200, {"secrets": [{"name": n} for n in secrets]}
        return 404, None

    return get


def run_actions(get, cfg: dict | None = None):
    texts = audit.workflow_texts(get, "o", "b")
    res, values = audit.audit_actions(get, "o", "b", texts)
    res.append(audit.audit_pins(get, "o", "b", cfg or {}, texts, values, {}))
    return {r.check: r for r in res}


def test_references_skip_reusable_inputs_and_github_token() -> None:
    variables, secrets = audit.references({"a": WORKFLOW, "b": REUSABLE})
    assert variables == {"DOCS_PUBLISH"}
    assert secrets == {"DEPLOY_TOKEN"}


def test_actions_all_good() -> None:
    res = run_actions(actions_fake({"DOCS_PUBLISH": "false"}, ["DEPLOY_TOKEN"]))
    assert all(r.status == "ok" for r in res.values()), res
    assert res["Suite pins meet declared requirements"].detail == "1 pins checked"


def test_unused_variable_and_secret_fail() -> None:
    res = run_actions(actions_fake({"DOCS_PUBLISH": "false", "OLD": "1"}, ["DEPLOY_TOKEN", "CONSUMER_TOKEN"]))
    assert res["Actions variables all read"].status == "fail"
    assert "OLD" in res["Actions variables all read"].detail
    assert res["Actions secrets all read"].status == "fail"
    assert "CONSUMER_TOKEN" in res["Actions secrets all read"].detail


def test_pin_in_variable_fails_and_is_checked_against_the_consumer() -> None:
    consumers = json.dumps([{"name": "b", "repo": "o/b", "setup": 'pip install "lib-a @ git+https://github.com/o/lib-a@v0.3.0"'}])
    res = run_actions(actions_fake({"DOCS_PUBLISH": "", "CONSUMER_REPOS": consumers}, ["DEPLOY_TOKEN"]))
    assert res["No pins or lists in variables"].status == "fail"
    assert "CONSUMER_REPOS" in res["No pins or lists in variables"].detail
    pins = res["Suite pins meet declared requirements"]
    assert pins.status == "fail"
    assert "variable CONSUMER_REPOS (b) pins lib-a v0.3.0; b needs lib-a>=0.5.0" in pins.detail


def test_consumer_list_in_a_variable_fails_but_its_requirements_files_pass() -> None:
    consumers = json.dumps([{"name": "b", "repo": "o/b", "setup": "pip install pytest -r consumer/requirements/suite.txt"}])
    res = run_actions(actions_fake({"DOCS_PUBLISH": "", "CONSUMER_REPOS": consumers}, ["DEPLOY_TOKEN"]))
    assert res["No pins or lists in variables"].status == "fail"  # a list belongs in a committed file
    assert res["Suite pins meet declared requirements"].status == "ok"


def test_stale_pin_in_a_requirements_file_or_repos_yml_fails() -> None:
    get = actions_fake({"DOCS_PUBLISH": ""}, ["DEPLOY_TOKEN"], suite="lib-a @ git+https://github.com/o/lib-a.git@v0.4.0\n")
    cfg = {"tests": {"setup": 'pip install "lib-a @ git+https://github.com/o/lib-a@v0.2.0"'}}
    detail = run_actions(get, cfg)["Suite pins meet declared requirements"].detail
    assert "repos.yml pins lib-a v0.2.0" in detail
    assert ".github/workflows/tests.yml pins lib-a v0.4.0" in detail


def test_commit_pins_are_not_compared() -> None:
    get = actions_fake({"DOCS_PUBLISH": ""}, ["DEPLOY_TOKEN"], suite="lib-a @ git+https://github.com/o/lib-a@944dcc188a45529e36c9498b1c6bf1b6dfdea60e\n")
    pins = run_actions(get)["Suite pins meet declared requirements"]
    assert pins.status == "ok" and pins.detail == "0 pins checked"


def test_token_without_variables_or_secrets_read_is_unknown() -> None:
    base = actions_fake({}, [])

    def get(path: str):
        if "/actions/" in path:
            return 403, None
        return base(path)

    res = run_actions(get)
    for check in ("Actions variables all read", "Actions secrets all read", "No pins or lists in variables"):
        assert res[check].status == "unknown"


def test_missing_bug_log_is_reported() -> None:
    res = audit.audit_repo(fake(GOOD_REPO, bug_log=False), "o", "r", {}, standard_version())
    assert [r.status for r in res if r.check == "Bug log page in docs/"] == ["fail"]


def test_bug_log_pattern_matches_the_pull_request_check() -> None:
    workflow = (ROOT / ".github/workflows/reusable-pr-title.yml").read_text()
    default = re.search(r"bug-log:\n(?:\s+\w+:.*\n)*?\s+default: '(.+)'", workflow).group(1)
    assert default == audit.BUG_LOG_RE.pattern
    for path in ("docs/d/D6_bug_log.md", "docs/frames/bug_log.md", "docs/d/D7_bug_log/blade.md"):
        assert audit.BUG_LOG_RE.match(path)
    for path in ("src/bug_log.md", "docs/d/bug_log.py", "README.md", "docs/d/D7_bug_log/a/b.md", "docs/d/D7_bug_index.md"):
        assert not audit.BUG_LOG_RE.match(path)


def test_pull_request_without_an_issue_is_reported() -> None:
    pulls = [
        {"number": 7, "merged_at": "2027-01-02T00:00:00Z", "body": "<!-- Closes #1 -->\nCloses #"},
        {"number": 8, "merged_at": "2027-01-02T00:00:00Z", "body": "Refs owner/other#4"},
        {"number": 9, "merged_at": "2027-01-02T00:00:00Z", "body": "", "user": {"login": "dependabot[bot]"}},
        {"number": 10, "merged_at": "2027-01-02T00:00:00Z", "body": "", "head": {"ref": "standard/sync"}},
        {"number": 11, "merged_at": "2026-01-01T00:00:00Z", "body": "before the rule"},
        {"number": 12, "merged_at": None, "body": "closed unmerged"},
    ]
    res = audit.audit_repo(fake(GOOD_REPO, pulls=pulls), "o", "r", {}, standard_version())
    [r] = [r for r in res if r.check == "Merged pull requests link an issue"]
    assert (r.status, r.detail) == ("fail", "no linked issue: #7")


def test_issue_pattern_matches_the_pull_request_check() -> None:
    workflow = (ROOT / ".github/workflows/reusable-pr-title.yml").read_text()
    link = re.search(r'LINK = r"(.+)"\n', workflow).group(1)
    assert link == audit.ISSUE_LINK_RE.pattern
