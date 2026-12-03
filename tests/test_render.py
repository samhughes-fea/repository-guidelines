"""Checks of the sync files and scripts/render.py."""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import render  # noqa: E402

REPOS = list(yaml.safe_load((ROOT / "repos.yml").read_text())["repos"])
PROFILES = {"python-package", "data-repo"}

# Words that must never appear in synced (public) text. The confidential ones
# are not written here, because this repository is public: they come from the
# PRIVATE_WORDS environment variable (the Actions secret of the same name), one
# word or phrase per line or separated by "|".
_secret_words = [w.strip() for w in re.split(r"[|\n]", os.environ.get("PRIVATE_WORDS", "")) if w.strip()]
PRIVATE_WORDS = re.compile("|".join(map(re.escape, _secret_words)), re.IGNORECASE) if _secret_words else None


def synced_sources() -> list[Path]:
    return sorted(p for p in (ROOT / "sync").rglob("*") if p.is_file() and p.name != "README.md") + sorted(
        (ROOT / "standards").glob("*.md")
    )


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


@pytest.mark.parametrize("path", synced_sources(), ids=lambda p: str(p.relative_to(ROOT)))
def test_synced_text_is_public(path: Path) -> None:
    if PRIVATE_WORDS is None:
        pytest.skip("PRIVATE_WORDS is not set")
    assert not PRIVATE_WORDS.search(path.read_text()), f"{path} names something private"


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
