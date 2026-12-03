"""scripts/check_links.py against a small tree of Markdown files."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import check_links  # noqa: E402


def tree(tmp_path: Path, files: dict[str, str]) -> Path:
    for rel, text in files.items():
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    return tmp_path


def test_relative_links_that_resolve_pass(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(check_links, "ROOT", tree(tmp_path, {"a.md": "[b](docs/b.md#part) [web](https://example.invalid)", "docs/b.md": "[a](../a.md)"}))
    assert check_links.main() == 0
    assert "all relative links resolve" in capsys.readouterr().out


def test_a_missing_target_fails_and_is_named(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(check_links, "ROOT", tree(tmp_path, {"a.md": "[gone](missing.md)"}))
    assert check_links.main() == 1
    assert "a.md: missing.md" in capsys.readouterr().out


def test_synced_blocks_and_dependencies_are_skipped(tmp_path, monkeypatch):
    monkeypatch.setattr(check_links, "ROOT", tree(tmp_path, {"sync/x.md": "[t](only-in-target.md)", "node_modules/p/r.md": "[t](nope.md)"}))
    assert check_links.main() == 0
