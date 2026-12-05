"""The `issue` job of reusable-pr-title.yml finds the issues a pull request body
links (standards/workflow.md#1-issue). The job's script is run here as CI runs it."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
JOB = yaml.safe_load((ROOT / ".github/workflows/reusable-pr-title.yml").read_text())["jobs"]["issue"]
SCRIPT = next(s["run"] for s in JOB["steps"] if s.get("shell") == "python3 {0}")


def refs(body: str, tmp_path: Path) -> list[str]:
    (tmp_path / "body.md").write_text(body + "\n", encoding="utf-8")
    env = {**os.environ, "RUNNER_TEMP": str(tmp_path), "REPO": "owner/tool"}
    subprocess.run([sys.executable, "-c", SCRIPT], check=True, env=env, capture_output=True)
    return (tmp_path / "refs.txt").read_text(encoding="utf-8").splitlines()


@pytest.mark.parametrize(
    ("body", "found"),
    [
        ("## What and why\n\nCloses #12", ["owner/tool 12"]),
        ("Fixes #3 and refs #4.\nResolved: #3", ["owner/tool 3", "owner/tool 4"]),
        ("Part of owner/kernel#7", ["owner/kernel 7"]),
        ("Refs https://github.com/owner/kernel/issues/8", ["owner/kernel 8"]),
        ("closes #5", ["owner/tool 5"]),
    ],
)
def test_links_are_found(body: str, found: list[str], tmp_path: Path) -> None:
    assert refs(body, tmp_path) == found


@pytest.mark.parametrize(
    "body",
    [
        "## What and why\n\nCloses #\n",  # the template, unfilled
        "<!-- e.g. Closes #12 -->\nA change.",
        "```\nCloses #12\n```",
        "See #12 for the background.",  # no linking keyword
        "Discloses #12",  # a keyword only as a whole word
        "",
    ],
)
def test_no_link_is_found(body: str, tmp_path: Path) -> None:
    assert refs(body, tmp_path) == []
