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
PRIVATE_WORDS = re.compile("|".join(map(re.escape, ["repository-guidelines", *_secret_words])), re.IGNORECASE)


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


@pytest.mark.parametrize("path", synced_sources(), ids=lambda p: str(p.relative_to(ROOT)))
def test_synced_text_is_public(path: Path) -> None:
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
    assert (tmp_path / "docs/conventions/standard/README.md").is_file()
    assert (tmp_path / ".github/repo.yml").is_file()
    assert (tmp_path / ".github/workflows/pr-title.yml").is_file()
    profile = yaml.safe_load((tmp_path / ".github/repo.yml").read_text())["profile"]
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


def test_existing_repo_yml_is_kept(tmp_path: Path) -> None:
    own = tmp_path / ".github/repo.yml"
    own.parent.mkdir(parents=True)
    own.write_text("profile: python-package\npackage: shell_fem\nscopes: [mine]\n")
    render.main(["--repo", "shell-fem", "--target", str(tmp_path)])
    assert own.read_text().endswith("scopes: [mine]\n")


def test_headers_name_the_version(tmp_path: Path) -> None:
    render.main(["--repo", "1d-fem", "--target", str(tmp_path)])
    version = render.standard_version()
    head = (tmp_path / ".github/workflows/release.yml").read_text().splitlines()[0]
    assert version in head and head.startswith("#")
    head = (tmp_path / "docs/conventions/standard/commits.md").read_text().splitlines()[0]
    assert version in head and head.startswith("<!--")
