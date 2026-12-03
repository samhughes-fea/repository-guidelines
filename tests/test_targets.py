"""scripts/targets.py against a repos.yml of its own."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import targets  # noqa: E402


def with_repos(tmp_path: Path, monkeypatch) -> None:
    (tmp_path / "repos.yml").write_text("repos:\n  alpha: {}\n  beta: {}\n")
    monkeypatch.setattr(targets, "ROOT", tmp_path)


def test_no_names_means_every_repository(tmp_path, monkeypatch):
    with_repos(tmp_path, monkeypatch)
    assert targets.targets("") == ["alpha", "beta"]
    assert targets.targets(" , ") == ["alpha", "beta"]


def test_names_are_trimmed_and_kept_in_the_order_asked(tmp_path, monkeypatch):
    with_repos(tmp_path, monkeypatch)
    assert targets.targets(" beta,alpha ") == ["beta", "alpha"]


def test_unknown_names_are_dropped_with_a_warning(tmp_path, monkeypatch, capsys):
    with_repos(tmp_path, monkeypatch)
    assert targets.targets("alpha, gamma") == ["alpha"]
    assert "::warning::gamma is not in repos.yml" in capsys.readouterr().err
