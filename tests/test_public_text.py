"""Every public text in this repository is free of confidential words.

The repository is public, and so are its commit messages, pull request titles
and bodies. The confidential words are not written here: they come from the
PRIVATE_WORDS environment variable (the Actions secret of the same name), one
word or phrase per line or separated by "|". A hit is reported by file and line,
never by the word, so a failing run does not publish it.

PR_TEXT, when set, names a file holding the pull request's title, body and
commit messages, which the checks workflow writes; it is scanned as well.
"""

from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

_words = [w.strip() for w in re.split(r"[|\n]", os.environ.get("PRIVATE_WORDS", "")) if w.strip()]
PRIVATE_WORDS = re.compile("|".join(map(re.escape, _words)), re.IGNORECASE) if _words else None


def tracked_text() -> list[tuple[str, str]]:
    names = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, check=True, capture_output=True).stdout.split(b"\0")
    out = []
    for raw in filter(None, names):
        name = raw.decode()
        try:
            out.append((name, (ROOT / name).read_text(encoding="utf-8")))
        except (UnicodeDecodeError, IsADirectoryError, FileNotFoundError):
            continue  # binary, or a submodule
    if os.environ.get("PR_TEXT"):
        out.append(("pull request title, body and commit messages", Path(os.environ["PR_TEXT"]).read_text(encoding="utf-8")))
    return out


def hits(texts: list[tuple[str, str]], pattern: re.Pattern[str]) -> list[str]:
    found = []
    for i, (name, text) in enumerate(texts, 1):
        # A name that holds a word is itself never printed: it is reported by
        # its position in `git ls-files`.
        shown = f"tracked file {i} (its name holds one)" if pattern.search(name) else name
        if shown != name:
            found.append(shown)
        found += [f"{shown}:{n}" for n, line in enumerate(text.splitlines(), 1) if pattern.search(line)]
    return found


def test_public_text_names_nothing_private() -> None:
    if PRIVATE_WORDS is None:
        pytest.skip("PRIVATE_WORDS is not set")
    found = hits(tracked_text(), PRIVATE_WORDS)
    assert not found, "confidential words in: " + ", ".join(found)


def test_hits_report_place_not_word() -> None:
    texts = [("a.md", "fine\nthe Secret Thing\n"), ("secret-thing/b.md", "fine")]
    found = hits(texts, re.compile(r"secret[ -]thing", re.IGNORECASE))
    assert found == ["a.md:2", "tracked file 2 (its name holds one)"]
    assert not any("secret" in f.lower() for f in found)
