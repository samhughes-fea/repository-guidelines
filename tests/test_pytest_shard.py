"""shared/pytest_shard.py: the split of a full test run (standards/ci.md#splitting-the-full-run)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SHARED = Path(__file__).resolve().parents[1] / "shared"
sys.path.insert(0, str(SHARED))

import pytest_shard  # noqa: E402


@pytest.mark.parametrize("count", [1, 2, 3, 7])
def test_every_file_is_in_exactly_one_share(count: int) -> None:
    files = {f"tests/test_{i}.py" for i in range(20)}
    split = pytest_shard.shares(files, {"tests/test_3.py": 90, "tests/test_gone.py": 500}, count)
    assert len(split) == count
    assert sorted(f for share in split for f in share) == sorted(files)


def test_the_times_balance_the_shares() -> None:
    weights = {"a": 60, "b": 30, "c": 20, "d": 10}
    assert pytest_shard.shares(set(weights), weights, 2) == [{"a"}, {"b", "c", "d"}]


def test_merge_adds_the_shares_and_drops_short_files() -> None:
    assert pytest_shard.merge([{"b": 2.04, "a": 0.6}, {"a": 0.7, "c": 0.2}]) == {"a": 1.3, "b": 2.0}


def _suite(root: Path) -> Path:
    tests = root / "tests"
    tests.mkdir()
    for i in range(5):
        (tests / f"test_{i}.py").write_text(
            "import pytest\n@pytest.mark.parametrize('n', range(3))\ndef test_n(n):\n    pass\n")
    (tests / "shard_weights.json").write_text(json.dumps({"tests/test_4.py": 9}))
    (root / "pytest.ini").write_text("[pytest]\ntestpaths = tests\n")
    return root


def _run(root: Path, **env: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-p", "pytest_shard", "-v"],
        cwd=root, capture_output=True, text=True, env={**os.environ, "PYTHONPATH": str(SHARED), **env})


def test_the_shares_of_a_run_hold_every_test_once(tmp_path: Path) -> None:
    root, ran, files = _suite(tmp_path), [], {}
    for shard in ("1", "2"):
        times = tmp_path / f"times-{shard}.json"
        result = _run(root, PYTEST_SHARD=shard, PYTEST_SHARDS="2", PYTEST_SHARD_TIMES=str(times))
        assert result.returncode == 0, result.stdout + result.stderr
        ran += [line.split()[0] for line in result.stdout.splitlines() if " PASSED" in line]
        files[shard] = set(json.loads(times.read_text()))
    assert sorted(ran) == [f"tests/test_{i}.py::test_n[{n}]" for i in range(5) for n in range(3)]
    assert files["1"] == {"tests/test_4.py"}


@pytest.mark.parametrize("env", [
    {}, {"PYTEST_SHARD": "3", "PYTEST_SHARDS": "2"}, {"PYTEST_SHARD": "x", "PYTEST_SHARDS": "2"},
])
def test_a_share_that_does_not_exist_is_refused(tmp_path: Path, env: dict[str, str]) -> None:
    result = _run(_suite(tmp_path), **env)
    assert result.returncode == 4 and "PYTEST_SHARD" in result.stderr
