"""Checks of the sync files and scripts/render.py."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import render  # noqa: E402

REPOS = list(yaml.safe_load((ROOT / "repos.yml").read_text())["repos"])
PROFILES = {"python-package", "data-repo"}

def test_repos_yml_is_complete() -> None:
    data = yaml.safe_load((ROOT / "repos.yml").read_text())
    for name, cfg in data["repos"].items():
        assert cfg["profile"] in PROFILES, name
        if cfg["profile"] == "python-package":
            assert cfg.get("package"), name
        assert cfg.get("scopes"), name
        assert isinstance(cfg.get("layer"), int) and cfg["layer"] >= 1, f"{name}: layer"


def test_siblings_are_installed_from_lower_layers() -> None:
    data = yaml.safe_load((ROOT / "repos.yml").read_text())
    repos = data["repos"]
    pin = re.compile(rf"github\.com/{re.escape(data['owner'])}/([A-Za-z0-9_.-]+)@")
    for name, cfg in repos.items():
        tests = cfg.get("tests", {})
        text = " ".join(str(tests.get(k, "")) for k in ("setup", "install"))
        for sibling in pin.findall(text):
            assert sibling in repos, f"{name} installs {sibling}, which repos.yml does not list"
            assert repos[sibling]["layer"] < cfg["layer"], f"{name} (layer {cfg['layer']}) installs {sibling} (layer {repos[sibling]['layer']})"


def test_shared_blocks_are_rendered_from_the_standard(tmp_path: Path) -> None:
    render.main(["--repo", REPOS[0], "--target", str(tmp_path)])
    agents = (tmp_path / "AGENTS.md").read_text()
    standard = (ROOT / "standards/agents.md").read_text()
    titles = re.findall(r"^\d+\. \*\*([^*]+)\*\*", standard, re.M)
    assert titles and titles == re.findall(r"^\d+\. \*\*([^*]+)\*\*", agents, re.M)
    template = (tmp_path / ".github/pull_request_template.md").read_text()
    checklist = re.findall(r"^- \[ \] .*$", (ROOT / "standards/pull-requests.md").read_text(), re.M)
    assert checklist and checklist == re.findall(r"^- \[ \] .*$", template, re.M)
    for text in (agents, template):
        assert not re.search(r"\]\([a-z0-9-]+\.md", text), "a relative link to a standard page would break in a tool repository"


@pytest.mark.parametrize("path", sorted((ROOT / "sync").rglob("*.yml")), ids=lambda p: str(p.relative_to(ROOT)))
def test_synced_yaml_parses(path: Path) -> None:
    yaml.safe_load(path.read_text().replace("@@", "x"))


@pytest.mark.parametrize("repo", REPOS)
def test_render_into_empty_target(repo: str, tmp_path: Path) -> None:
    assert render.main(["--repo", repo, "--target", str(tmp_path)]) == 0
    for path in tmp_path.rglob("*"):
        if path.is_file():
            text = path.read_text()
            assert "@@" not in text, f"placeholder left in {path}"
            if path.suffix in {".yml", ".yaml"}:
                yaml.safe_load(text)
    assert not (tmp_path / "docs/conventions/standard").exists()
    assert not (tmp_path / ".github/repo.yml").exists()
    assert (tmp_path / ".github/workflows/pr-title.yml").is_file()
    profile = yaml.safe_load((ROOT / "repos.yml").read_text())["repos"][repo]["profile"]
    assert (tmp_path / ".github/workflows/release.yml").is_file() == (profile == "python-package")
    # A second run changes nothing.
    assert render.main(["--repo", repo, "--target", str(tmp_path), "--check"]) == 0


def test_block_keeps_local_text(tmp_path: Path) -> None:
    agents = tmp_path / "AGENTS.md"
    agents.write_text("# Rules\n\nIntro.\n\n## Hard rules\n\n1. Local rule.\n")
    render.main(["--repo", "shell-fem", "--target", str(tmp_path)])
    text = agents.read_text()
    assert text.startswith("# Rules\n")
    assert "1. Local rule." in text
    assert text.count("guidelines:start") == 1
    # Re-rendering replaces the block in place, not a second copy.
    render.main(["--repo", "shell-fem", "--target", str(tmp_path)])
    assert agents.read_text() == text


@pytest.mark.parametrize(
    ("before", "after"),
    [
        (None, "# CLAUDE.md\n\n@AGENTS.md\n"),
        ("# CLAUDE.md\n\nFollow [AGENTS.md](AGENTS.md).\n", "# CLAUDE.md\n\n@AGENTS.md\n\nFollow [AGENTS.md](AGENTS.md).\n"),
        ("Local text.\n", "@AGENTS.md\n\nLocal text.\n"),
        # Already imported, wherever the line is: nothing changes.
        ("# Notes\n\nLocal.\n\n@./AGENTS.md\n", "# Notes\n\nLocal.\n\n@./AGENTS.md\n"),
        # Claude Code imports nothing from code or a comment.
        ("# N\n\n`@AGENTS.md`\n", "# N\n\n@AGENTS.md\n\n`@AGENTS.md`\n"),
        ("# N\n\n```\n@AGENTS.md\n```\n", "# N\n\n@AGENTS.md\n\n```\n@AGENTS.md\n```\n"),
        ("# N\n\n<!-- @AGENTS.md -->\n", "# N\n\n@AGENTS.md\n\n<!-- @AGENTS.md -->\n"),
    ],
)
def test_claude_md_imports_agents_md(tmp_path: Path, before: str | None, after: str) -> None:
    path = tmp_path / "CLAUDE.md"
    if before is not None:
        path.write_text(before)
    for _ in range(2):  # a second run changes nothing
        render.main(["--repo", "shell-fem", "--target", str(tmp_path)])
        assert path.read_text() == after


def test_retired_copies_are_deleted(tmp_path: Path) -> None:
    old = tmp_path / "docs/conventions/standard"
    old.mkdir(parents=True)
    (old / "commits.md").write_text("old copy\n")
    (tmp_path / ".github").mkdir()
    (tmp_path / ".github/repo.yml").write_text("profile: python-package\n")
    (tmp_path / "docs/conventions/TESTING.md").write_text("the repository's own page\n")
    assert render.main(["--repo", "shell-fem", "--target", str(tmp_path), "--check"]) == 1
    assert old.exists()
    render.main(["--repo", "shell-fem", "--target", str(tmp_path)])
    assert not old.exists() and not (tmp_path / ".github/repo.yml").exists()
    assert (tmp_path / "docs/conventions/TESTING.md").is_file()


def test_callers_use_the_shared_workflows(tmp_path: Path) -> None:
    render.main(["--repo", "implicit-geometry-kernel", "--target", str(tmp_path)])
    release = yaml.safe_load((tmp_path / ".github/workflows/release.yml").read_text())
    job = release["jobs"]["release"]
    assert job["uses"] == f"samhughes-fea/repository-guidelines/.github/workflows/reusable-release.yml@{render.workflows_sha()}"
    assert job["with"]["package"] == "implicit_geometry_kernel"
    assert job["with"]["version-line"] == "0.9"
    assert job["with"]["stable"] is False
    title = yaml.safe_load((tmp_path / ".github/workflows/pr-title.yml").read_text())
    assert title["jobs"]["conventional"]["with"]["scopes"].split()[0] == "sdf"
    for name in ("pr-title", "label-sync", "codeql", "release"):
        uses = yaml.safe_load((tmp_path / f".github/workflows/{name}.yml").read_text())
        (job,) = uses["jobs"].values()
        path, ref = job["uses"].split("/", 2)[2].split("@")
        assert (ROOT / path).is_file(), path
        assert re.fullmatch(r"[0-9a-f]{40}", ref), ref
    sync = yaml.safe_load((tmp_path / ".github/workflows/label-sync.yml").read_text())
    assert sync["jobs"]["sync"]["with"]["guidelines-ref"] == render.workflows_sha()
    agents = (tmp_path / "AGENTS.md").read_text()
    assert "docs/internal/REFACTOR_PLAN.md" in agents
    assert "https://github.com/samhughes-fea/repository-guidelines/blob/main/standards/commits.md" in agents


def test_headers_name_the_version(tmp_path: Path) -> None:
    render.main(["--repo", "1d-fem", "--target", str(tmp_path)])
    version = render.standard_version()
    head = (tmp_path / ".github/workflows/release.yml").read_text().splitlines()[0]
    assert version in head and head.startswith("#")
    head = (tmp_path / "CODE_OF_CONDUCT.md").read_text().splitlines()[0]
    assert version in head and head.startswith("<!--")


def _values(tmp_path: Path, **extra: object) -> Path:
    values = {
        "repo": "a-private-pipeline",
        "owner": "samhughes-fea",
        "private": True,
        "profile": "python-package",
        "package": "pipeline",
        "version-file": "src/__init__.py",
        "python": ["3.11", "3.12"],
        "scopes": {"run": "The pipeline"},
        **extra,
    }
    path = tmp_path / "standard.yml"
    path.write_text(yaml.safe_dump(values))
    return path


def test_render_from_a_values_file(tmp_path: Path) -> None:
    target = tmp_path / "repo"
    (target / ".github/workflows").mkdir(parents=True)
    (target / ".github/workflows/codeql.yml").write_text("name: codeql\n")
    values = _values(tmp_path)
    assert render.main(["--values", str(values), "--target", str(target)]) == 0
    workflows = {p.name for p in (target / ".github/workflows").iterdir()}
    assert {"pr-title.yml", "label-sync.yml", "tests.yml", "release.yml"} <= workflows
    assert not workflows & {"codeql.yml", "private-words.yml"}, "a private repository gets no public-only workflow"
    release = yaml.safe_load((target / ".github/workflows/release.yml").read_text())
    assert release["jobs"]["release"]["with"]["version-file"] == "src/__init__.py"
    title = yaml.safe_load((target / ".github/workflows/pr-title.yml").read_text())
    assert title["jobs"]["conventional"]["with"]["scopes"] == "run"
    rules = yaml.safe_load((target / ".github/workflows/rules.yml").read_text())
    assert rules["jobs"]["rules"]["with"]["blade-results"] == "off", "that check guards public files"
    for path in target.rglob("*"):
        if path.is_file():
            assert "@@" not in path.read_text(), path
    assert render.main(["--values", str(values), "--target", str(target), "--check"]) == 0


def test_values_file_cannot_shadow_a_listed_repo(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        render.main(["--values", str(_values(tmp_path, repo=REPOS[0])), "--target", str(tmp_path / "t")])


def test_version_file_defaults_to_the_package(tmp_path: Path) -> None:
    render.main(["--repo", "bem", "--target", str(tmp_path)])
    release = yaml.safe_load((tmp_path / ".github/workflows/release.yml").read_text())
    assert release["jobs"]["release"]["with"]["version-file"] == "src/bem/__init__.py"


def test_examples_shards_default_to_one(tmp_path: Path) -> None:
    for repo, shards in (("plybook", 1), ("anisotropic-section-model", 4)):
        render.main(["--repo", repo, "--target", str(tmp_path / repo)])
        tests = yaml.safe_load((tmp_path / repo / ".github/workflows/tests.yml").read_text())
        assert tests["jobs"]["tests"]["with"]["examples-shards"] == shards


def test_test_shards_default_to_one(tmp_path: Path) -> None:
    for repo, shards in (("plybook", 1), ("anisotropic-section-model", 3)):
        render.main(["--repo", repo, "--target", str(tmp_path / repo)])
        tests = yaml.safe_load((tmp_path / repo / ".github/workflows/tests.yml").read_text())
        assert tests["jobs"]["tests"]["with"]["test-shards"] == shards


def test_gate_python_and_dist_defaults(tmp_path: Path) -> None:
    values = {"repo": "example", "owner": "samhughes-fea", "profile": "python-package",
              "package": "example", "python": ["3.11", "3.12"], "pypi": False, "docs-site": False,
              "scopes": {"core": "Core"}}
    for tests, gate, dist in (({}, "[]", "worksteal"),
                              ({"gate-python": ["3.11"], "dist": "loadgroup"}, '["3.11"]', "loadgroup")):
        file = tmp_path / "standard.yml"
        file.write_text(yaml.safe_dump({**values, "tests": tests}))
        render.main(["--values", str(file), "--target", str(tmp_path / dist)])
        rendered = yaml.safe_load((tmp_path / dist / ".github/workflows/tests.yml").read_text())
        given = rendered["jobs"]["tests"]["with"]
        assert given["gate-python"] == gate and given["dist"] == dist


def test_gate_python_is_part_of_python() -> None:
    for name, cfg in yaml.safe_load((ROOT / "repos.yml").read_text())["repos"].items():
        assert set(cfg.get("tests", {}).get("gate-python", [])) <= set(cfg.get("python", [])), name


def test_a_repository_may_keep_its_own_tests_workflow(tmp_path: Path) -> None:
    own = tmp_path / ".github/workflows/tests.yml"
    own.parent.mkdir(parents=True)
    own.write_text("name: tests\n")
    render.main(["--repo", "implicit-geometry-kernel", "--target", str(tmp_path)])
    assert own.read_text() == "name: tests\n"
    assert (own.parent / "release.yml").is_file()


@pytest.mark.parametrize("event, fast, gate, python, coverage", [
    ("pull_request", "true", "[]", ["3.11", "3.13"], "3.13"),
    ("pull_request", "true", '["3.11"]', ["3.11"], "3.11"),
    ("pull_request", "false", '["3.11"]', ["3.11", "3.12", "3.13"], "3.13"),
    ("push", "false", "[]", ["3.11", "3.12", "3.13"], "3.13"),
    ("push", "false", '["3.11"]', ["3.11"], "3.11"),
    ("schedule", "false", '["3.11"]', ["3.11", "3.12", "3.13"], "3.13"),
])
def test_the_lane_picks_the_python_versions(
    tmp_path: Path, event: str, fast: str, gate: str, python: list[str], coverage: str
) -> None:
    result, out = _lane(tmp_path, EVENT=event, FAST=fast, GATE=gate)
    assert result.returncode == 0, result.stdout + result.stderr
    assert json.loads(out["python"]) == python and out["coverage"] == coverage
    assert out["newest"] == "3.13" and out["marker"] == ("not slow" if fast == "true" else "")


def test_the_lane_refuses_an_unknown_gate_version(tmp_path: Path) -> None:
    result, _ = _lane(tmp_path, EVENT="push", FAST="false", GATE='["3.10"]')
    assert result.returncode == 1 and "3.10" in result.stdout


@pytest.mark.parametrize("fast, given, shards", [
    ("false", "3", [1, 2, 3]), ("false", "1", [1]), ("true", "3", [1]),
])
def test_only_a_full_run_is_split(tmp_path: Path, fast: str, given: str, shards: list[int]) -> None:
    result, out = _lane(tmp_path, EVENT="pull_request", FAST=fast, GATE="[]", TEST_SHARDS=given)
    assert result.returncode == 0, result.stdout + result.stderr
    assert json.loads(out["test-shards"]) == shards and out["test-shard-count"] == str(len(shards))


def test_the_lane_refuses_a_bad_shard_count(tmp_path: Path) -> None:
    result, _ = _lane(tmp_path, EVENT="push", FAST="false", GATE="[]", TEST_SHARDS="0")
    assert result.returncode == 1 and "test-shards" in result.stdout


@pytest.mark.parametrize("changed, passes", [
    ({}, True), ({"coverage": "skipped"}, True), ({"coverage": "failure"}, False),
    ({"pytest": "failure", "coverage": "skipped"}, False), ({"pytest": "skipped"}, False),
    ({"examples": "cancelled"}, False),
])
def test_the_result_job(changed: dict[str, str], passes: bool) -> None:
    job = yaml.safe_load((ROOT / ".github/workflows/reusable-tests.yml").read_text())["jobs"]["result"]
    results = {**dict.fromkeys(job["needs"], "success"), **changed}
    run = subprocess.run(
        ["bash", "-e", "-c", job["steps"][0]["run"]], capture_output=True, text=True,
        env={"PATH": os.environ["PATH"], "RESULTS": json.dumps({k: {"result": v} for k, v in results.items()})})
    assert (run.returncode == 0) == passes, run.stdout + run.stderr


def _lane(tmp_path: Path, **env: str) -> tuple[subprocess.CompletedProcess[str], dict[str, str]]:
    """Run the plan step of reusable-tests.yml, as Actions would."""
    workflow = yaml.safe_load((ROOT / ".github/workflows/reusable-tests.yml").read_text())
    (step,) = workflow["jobs"]["plan"]["steps"]
    output = tmp_path / "output"
    output.touch()
    result = subprocess.run(
        ["bash", "-e", "-c", step["run"]], capture_output=True, text=True,
        env={"PATH": os.environ["PATH"], "PYTHONS": '["3.11", "3.12", "3.13"]', "SHARDS": "1", "TEST_SHARDS": "1",
             "GITHUB_OUTPUT": str(output), "GITHUB_STEP_SUMMARY": str(tmp_path / "summary"), **env})
    return result, dict(line.split("=", 1) for line in output.read_text().splitlines())


@pytest.mark.parametrize("marker, cover, expected", [
    ("not slow", "", ["-m", "not slow"]),
    ("", "pkg", ["-m", "", "--cov=pkg"]),
])
def test_the_pytest_arguments(tmp_path: Path, marker: str, cover: str, expected: list[str]) -> None:
    """The Tests step, with a stand-in ``python`` that prints its arguments."""
    workflow = yaml.safe_load((ROOT / ".github/workflows/reusable-tests.yml").read_text())
    (step,) = [s for s in workflow["jobs"]["pytest"]["steps"] if s.get("name") == "Tests"]
    assert {step["env"][f"{lib}_NUM_THREADS"] for lib in ("OMP", "OPENBLAS", "MKL")} == {"1"}
    fake = tmp_path / "python"
    fake.write_text("#!/bin/sh\nprintf '%s\\n' \"$@\"\n")
    fake.chmod(0o755)
    out = subprocess.run(
        ["bash", "-e", "-c", step["run"]], capture_output=True, text=True, check=True,
        env={"PATH": f"{tmp_path}:{os.environ['PATH']}", "MARKER": marker, "COVER": cover,
             "DIST": "worksteal", "FLOOR": "0", "PYTEST_SHARDS": "1", "VERSION": "3.12", "GITHUB_STEP_SUMMARY": str(tmp_path / "summary")})
    args = out.stdout.splitlines()
    i = args.index("-m", args.index("pytest"))
    assert args[i:i + len(expected)] == expected
    assert args[args.index("--dist") + 1] == "worksteal"


@pytest.mark.parametrize("version, cover, core", [
    ("3.11", "pkg", ""), ("3.12", "pkg", "sysmon"), ("3.13", "pkg", "sysmon"), ("3.12", "", ""),
])
def test_the_coverage_core(tmp_path: Path, version: str, cover: str, core: str) -> None:
    """The Tests step, with a stand-in ``python`` that prints the coverage core."""
    workflow = yaml.safe_load((ROOT / ".github/workflows/reusable-tests.yml").read_text())
    (step,) = [s for s in workflow["jobs"]["pytest"]["steps"] if s.get("name") == "Tests"]
    fake = tmp_path / "python"
    fake.write_text('#!/bin/sh\necho "core=$COVERAGE_CORE"\n')
    fake.chmod(0o755)
    env = {k: v for k, v in os.environ.items() if k != "COVERAGE_CORE"}
    out = subprocess.run(
        ["bash", "-e", "-c", step["run"]], capture_output=True, text=True, check=True,
        env={**env, "PATH": f"{tmp_path}:{env['PATH']}", "MARKER": "", "COVER": cover, "VERSION": version,
             "DIST": "worksteal", "FLOOR": "0", "PYTEST_SHARDS": "1",
             "GITHUB_STEP_SUMMARY": str(tmp_path / "summary")})
    assert out.stdout.strip() == f"core={core}"
