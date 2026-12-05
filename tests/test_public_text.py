"""Every public text in this repository is free of confidential words.

The repository is public, and so are its commit messages, pull request titles
and bodies. The scan is ``shared/private_words.py``, the same one every public
repository runs through ``reusable-private-words.yml``. The words come from the
PRIVATE_WORDS environment variable (the Actions secret of the same name); PR_TEXT,
when set, names a file holding the pull request's title, body and commit
messages, which the checks workflow writes.
"""

from __future__ import annotations

import importlib.util
import os
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("private_words", ROOT / "shared" / "private_words.py")
private_words = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(private_words)

PRIVATE_WORDS = private_words.pattern(os.environ.get("PRIVATE_WORDS", ""))


def test_public_text_names_nothing_private() -> None:
    if PRIVATE_WORDS is None:
        pytest.skip("PRIVATE_WORDS is not set")
    found = private_words.hits(private_words.tracked_text(ROOT, os.environ.get("PR_TEXT")), PRIVATE_WORDS)
    assert not found, "confidential words in: " + ", ".join(found)


def test_hits_report_place_not_word() -> None:
    texts = [("a.md", "fine\nthe Secret Thing\n"), ("secret-thing/b.md", "fine")]
    found = private_words.hits(texts, re.compile(r"secret[ -]thing", re.IGNORECASE))
    assert found == ["a.md:2", "tracked file 2 (its name holds one)"]
    assert not any("secret" in f.lower() for f in found)


def test_words_split_on_lines_and_bars() -> None:
    words = private_words.pattern("alpha|beta\n gamma delta \n")
    assert words.search("an ALPHA here") and words.search("gamma delta") and not words.search("gamma")


def test_empty_words_scan_nothing() -> None:
    assert private_words.pattern(" \n|") is None
