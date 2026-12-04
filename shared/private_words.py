"""Scan a repository's public text for confidential words.

The words are not written anywhere public: they come from the PRIVATE_WORDS
environment variable (an Actions secret of the same name), one word or phrase
per line or separated by "|". Every file git tracks is scanned, and so is the
file named by PR_TEXT when it is set (a pull request's title, body and commit
messages). A hit is reported by file and line, never by the word, so a failing
run does not publish it; a file whose name holds a word is reported by its
position in `git ls-files`.

Usage: python private_words.py [ROOT]   (ROOT defaults to the working directory)
Exit status: 0 clean, 1 hits, 2 no words to scan for.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path


def pattern(raw: str) -> re.Pattern[str] | None:
    words = [w.strip() for w in re.split(r"[|\n]", raw) if w.strip()]
    return re.compile("|".join(map(re.escape, words)), re.IGNORECASE) if words else None


def tracked_text(root: Path, pr_text: str | None = None) -> list[tuple[str, str]]:
    names = subprocess.run(["git", "ls-files", "-z"], cwd=root, check=True, capture_output=True).stdout.split(b"\0")
    out = []
    for raw in filter(None, names):
        name = raw.decode()
        try:
            out.append((name, (root / name).read_text(encoding="utf-8")))
        except (UnicodeDecodeError, IsADirectoryError, FileNotFoundError):
            continue  # binary, or a submodule
    if pr_text:
        out.append(("pull request title, body and commit messages", Path(pr_text).read_text(encoding="utf-8")))
    return out


def hits(texts: list[tuple[str, str]], words: re.Pattern[str]) -> list[str]:
    found = []
    for i, (name, text) in enumerate(texts, 1):
        shown = f"tracked file {i} (its name holds one)" if words.search(name) else name
        if shown != name:
            found.append(shown)
        found += [f"{shown}:{n}" for n, line in enumerate(text.splitlines(), 1) if words.search(line)]
    return found


def main(argv: list[str]) -> int:
    root = Path(argv[1] if len(argv) > 1 else ".").resolve()
    words = pattern(os.environ.get("PRIVATE_WORDS", ""))
    if words is None:
        print("::error::PRIVATE_WORDS is empty, so nothing public is scanned for confidential words.")
        return 2
    found = hits(tracked_text(root, os.environ.get("PR_TEXT")), words)
    for place in found:
        print(f"::error::confidential word in {place}")
    print(f"{len(found)} confidential word(s) found" if found else "no confidential words found")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
