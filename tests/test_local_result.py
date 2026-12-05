"""scripts/local_result.py against a fake GitHub API and a scratch repository."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import local_result  # noqa: E402
from local_result import CONTEXT, Refused  # noqa: E402


def test_parse_remote_https_and_ssh():
    assert local_result.parse_remote("https://github.com/o/r.git\n") == ("o", "r")
    assert local_result.parse_remote("git@github.com:o/r-x") == ("o", "r-x")
    with pytest.raises(Refused):
        local_result.parse_remote("https://example.com/o/r.git")


def test_checkout_must_be_the_clean_head():
    local_result.check_checkout("a" * 40, "a" * 40, "", 1)
    with pytest.raises(Refused, match="pull/7/head"):
        local_result.check_checkout("a" * 40, "b" * 40, "", 7)
    with pytest.raises(Refused, match="local changes"):
        local_result.check_checkout("a" * 40, "a" * 40, "?? new.py\n", 1)


def test_existing_result():
    done = {"name": CONTEXT, "status": "completed"}
    assert local_result.existing_result([], []) is None
    assert local_result.existing_result([{"name": CONTEXT, "status": "queued"}], []) is None
    assert local_result.existing_result([{**done, "conclusion": "success"}], []) == "passed"
    assert local_result.existing_result([], [{"context": CONTEXT, "state": "success"}]) == "passed"
    assert local_result.existing_result([], [{"context": CONTEXT, "state": "pending"}]) is None
    with pytest.raises(Refused, match="does not overrule"):
        local_result.existing_result([{**done, "conclusion": "failure"}], [])


def make_repo(tmp_path: Path, test_body: str) -> tuple[Path, str]:
    repo = tmp_path / "tool"
    repo.mkdir()
    (repo / "pytest.ini").write_text("[pytest]\ntestpaths = .\n")
    # As in a real repository: a test run's caches are not local changes.
    (repo / ".gitignore").write_text("__pycache__/\n.pytest_cache/\n")
    (repo / "test_it.py").write_text(f"def test_it():\n    {test_body}\n")

    def git(*args: str) -> str:
        return subprocess.run(["git", "-C", str(repo), *args], check=True,
                              capture_output=True, text=True).stdout.strip()

    git("init", "-q")
    git("-c", "user.name=t", "-c", "user.email=t@example.com", "add", ".")
    git("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-m", "init")
    git("remote", "add", "origin", "https://github.com/o/tool.git")
    return repo, git("rev-parse", "HEAD")


class FakeGitHub:
    def __init__(self, head: str, runs: list[dict] | None = None):
        self.head = head
        self.runs = runs or []
        self.posted: list[tuple[str, dict]] = []

    def __call__(self, method, path, body):
        if method == "POST":
            self.posted.append((path, body))
            return 201, {}
        if path == "/repos/o/tool/pulls/5":
            return 200, {"state": "open", "head": {"sha": self.head}, "base": {"ref": "main"}}
        if "/check-runs" in path:
            return 200, {"check_runs": self.runs}
        if path.endswith("/status"):
            return 200, {"statuses": []}
        if "/compare/" in path:
            return 200, {"behind_by": 0}
        return 404, None


def args(repo: Path, **kw):
    base = {"repo_dir": str(repo), "pr": 5, "remote": "origin", "python": sys.executable,
            "dry_run": False, "yes": False, "pytest_args": ["-p", "no:cacheprovider"]}
    base.update(kw)
    return type("Args", (), base)()


def test_posts_success_after_passing_tests_and_a_yes(tmp_path):
    repo, head = make_repo(tmp_path, "assert True")
    gh = FakeGitHub(head)
    assert local_result.post_local_result(args(repo), gh, lambda q: True) == 0
    assert len(gh.posted) == 1
    path, body = gh.posted[0]
    assert path == f"/repos/o/tool/statuses/{head}"
    assert body["state"] == "success" and body["context"] == CONTEXT


def test_posts_nothing_on_failure_dry_run_or_no(tmp_path):
    repo, head = make_repo(tmp_path, "assert False")
    gh = FakeGitHub(head)
    assert local_result.post_local_result(args(repo, yes=True), gh, lambda q: True) != 0
    assert gh.posted == []

    (tmp_path / "b").mkdir()
    repo2, head2 = make_repo(tmp_path / "b", "assert True")
    gh2 = FakeGitHub(head2)
    assert local_result.post_local_result(args(repo2, dry_run=True), gh2, lambda q: True) == 0
    assert local_result.post_local_result(args(repo2), gh2, lambda q: False) == 1
    assert gh2.posted == []


def test_refuses_when_actions_failed(tmp_path):
    repo, head = make_repo(tmp_path, "assert True")
    gh = FakeGitHub(head, [{"name": CONTEXT, "status": "completed", "conclusion": "failure"}])
    with pytest.raises(Refused):
        local_result.post_local_result(args(repo, yes=True), gh, lambda q: True)
    assert gh.posted == []


def test_main_needs_a_token_to_post(monkeypatch, capsys):
    monkeypatch.delenv("GH_TOKEN", raising=False)
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    assert local_result.main(["--repo-dir", ".", "--pr", "1"]) == 2
    assert "GH_TOKEN" in capsys.readouterr().err
