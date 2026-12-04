"""Checks of the label convention: shared/labels.base.yml, shared/repo_labels.py,
the label values in repos.yml and the type-label check (standards/labels.md)."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "shared"))
sys.path.insert(0, str(ROOT / "scripts"))
import render  # noqa: E402
import repo_labels  # noqa: E402

BASE_TEXT = (ROOT / "shared/labels.base.yml").read_text()
BASE = yaml.safe_load(BASE_TEXT)
SHARED = repo_labels.base_names(BASE_TEXT)
REPOS = yaml.safe_load((ROOT / "repos.yml").read_text())["repos"]


def test_base_names_are_read_without_yaml() -> None:
    assert SHARED == {label["name"] for label in BASE}
    assert len(BASE) == len(SHARED), "a shared label is listed twice"


def test_shared_labels_are_well_formed() -> None:
    for label in BASE:
        assert re.fullmatch(r"[0-9a-f]{6}", label["color"]), label["name"]
        assert label.get("description"), label["name"]


def test_type_check_lists_the_shared_type_labels() -> None:
    section = BASE_TEXT.split("# Type:")[1].split("\n# ")[0]
    types = re.findall(r"^- name: (.+)$", section, re.M)
    workflow = (ROOT / ".github/workflows/reusable-pr-title.yml").read_text()
    listed = json.loads(re.search(r"types='(\[.*?\])'", workflow).group(1))
    assert types and listed == types


@pytest.mark.parametrize("repo", list(REPOS))
def test_repository_labels_build(repo: str) -> None:
    cfg = REPOS[repo]
    labels = repo_labels.build(render.scopes(cfg), cfg.get("labels", []), SHARED)
    assert [label["name"] for label in labels][: len(cfg["scopes"])] == [f"area: {s}" for s in cfg["scopes"]]


def test_guidelines_areas_match_its_scopes() -> None:
    title = yaml.safe_load((ROOT / ".github/workflows/pr-title.yml").read_text())
    scopes = title["jobs"]["conventional"]["with"]["scopes"].split()
    sync = yaml.safe_load((ROOT / ".github/workflows/label-sync.yml").read_text())
    areas = json.loads(sync["jobs"]["sync"]["with"]["areas"])
    assert list(areas) == scopes
    repo_labels.build(areas, [], SHARED)


@pytest.mark.parametrize(
    ("areas", "labels", "message"),
    [
        ({}, [], "at least one scope"),
        ({"Mesh": "x"}, [], "lower-case"),
        ({"mesh": ""}, [], "no description"),
        ({"examples": "x"}, [], "in the shared file"),
        ({"mesh": "x"}, [{"name": "bug", "color": "d73a4a"}], "in the shared file"),
        ({"mesh": "x"}, [{"name": "area: sdf", "color": "fef2c0"}], "come from the scopes"),
        ({"mesh": "x"}, [{"name": "local", "color": "red"}], "colour"),
        ({"mesh": "x"}, [{"name": "local", "color": "aaaaaa"}, {"name": "local", "color": "aaaaaa"}], "twice"),
    ],
)
def test_bad_values_are_refused(areas: dict, labels: list, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        repo_labels.build(areas, labels, SHARED)


def test_script_prints_a_label_file(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setenv("AREAS", json.dumps({"mesh": "Shell mesh (mesh/)"}))
    monkeypatch.setenv("LABELS", json.dumps([{"name": "local", "color": "aaaaaa", "description": "A local flag"}]))
    assert repo_labels.main([str(ROOT / "shared/labels.base.yml")]) == 0
    out = yaml.safe_load(capsys.readouterr().out)
    assert out == [
        {"name": "area: mesh", "color": "fef2c0", "description": "Shell mesh (mesh/)"},
        {"name": "local", "color": "aaaaaa", "description": "A local flag"},
    ]
    monkeypatch.setenv("AREAS", json.dumps({"examples": "x"}))
    assert repo_labels.main([str(ROOT / "shared/labels.base.yml")]) == 1
    assert "::error::" in capsys.readouterr().out


def test_caller_carries_the_repository_values(tmp_path: Path) -> None:
    (tmp_path / ".github").mkdir()
    (tmp_path / ".github/labels.yml").write_text("- name: old\n")
    render.main(["--repo", "shell-fem", "--target", str(tmp_path)])
    assert not (tmp_path / ".github/labels.yml").exists()
    caller = yaml.safe_load((tmp_path / ".github/workflows/label-sync.yml").read_text())
    inputs = caller["jobs"]["sync"]["with"]
    assert json.loads(inputs["areas"]) == REPOS["shell-fem"]["scopes"]
    assert json.loads(inputs["labels"]) == []
    triggers = caller[True] if True in caller else caller["on"]
    assert "schedule" in triggers
