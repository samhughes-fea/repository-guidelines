"""Run one share of a test suite, so CI can split a full run over parallel jobs.

A pytest plugin that `reusable-tests.yml` loads when a repository sets
`tests.test-shards` in `repos.yml` (standards/ci.md#splitting-the-full-run):

    PYTEST_SHARD=2 PYTEST_SHARDS=3 pytest -p pytest_shard

The share is made of whole test files, so a file's fixtures are built in one job
only: the longest file first, each to the share with the least time so far. The
times are the repository's `tests/shard_weights.json` (seconds per test file). They
only balance the shares: a file that is not listed counts as one second, and a
stale time makes one share longer, but every test is always in exactly one share.

With PYTEST_SHARD_TIMES set, the plugin also writes the seconds each test file took to
that path. To refresh the weights, merge the times of all the shares of one run:

    python pytest_shard.py times-1.json times-2.json times-3.json > tests/shard_weights.json
"""

from __future__ import annotations

import json
import os
import sys
from collections import Counter
from pathlib import Path

WEIGHTS = Path("tests/shard_weights.json")


def shares(files: set[str], weights: dict[str, float], count: int) -> list[set[str]]:
    """The files in ``count`` shares of about equal time.

    Every worker of every job works this out for itself, so it may depend only on
    the arguments, never on the order of a set.
    """
    loads = [0.0] * count
    split: list[set[str]] = [set() for _ in range(count)]
    for file in sorted(files, key=lambda f: (-float(weights.get(f, 1.0)), f)):
        i = loads.index(min(loads))
        loads[i] += float(weights.get(file, 1.0))
        split[i].add(file)
    return split


def merge(times: list[dict[str, float]]) -> dict[str, float]:
    """Seconds per test file over all the shares, without those under a second."""
    total: Counter[str] = Counter()
    for share in times:
        total.update(share)
    return {file: round(seconds, 1) for file, seconds in sorted(total.items()) if seconds >= 1.0}


def _file(nodeid: str) -> str:
    return nodeid.split("::")[0]


class Shard:
    def __init__(self, shard: int, count: int, root: Path, times: str | None) -> None:
        self.shard, self.count, self.root, self.times = shard, count, root, times
        self.seconds: Counter[str] = Counter()

    def pytest_collection_modifyitems(self, config, items) -> None:
        path = self.root / WEIGHTS
        weights = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        mine = shares({_file(i.nodeid) for i in items}, weights, self.count)[self.shard - 1]
        dropped = [i for i in items if _file(i.nodeid) not in mine]
        items[:] = [i for i in items if _file(i.nodeid) in mine]
        if dropped:
            config.hook.pytest_deselected(items=dropped)

    def pytest_runtest_logreport(self, report) -> None:
        self.seconds[_file(report.nodeid)] += report.duration

    def pytest_sessionfinish(self, session) -> None:
        # Under pytest-xdist the main process hears every worker's reports, so it writes.
        if self.times and not hasattr(session.config, "workerinput"):
            Path(self.times).write_text(json.dumps(self.seconds, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def pytest_configure(config) -> None:
    import pytest

    try:
        shard, count = int(os.environ["PYTEST_SHARD"]), int(os.environ["PYTEST_SHARDS"])
    except (KeyError, ValueError):
        raise pytest.UsageError("pytest_shard needs whole numbers in PYTEST_SHARD and PYTEST_SHARDS") from None
    if not 1 <= shard <= count:
        raise pytest.UsageError(f"PYTEST_SHARD is {shard}, not between 1 and PYTEST_SHARDS, {count}")
    config.pluginmanager.register(Shard(shard, count, config.rootpath, os.environ.get("PYTEST_SHARD_TIMES")))


def main(paths: list[str]) -> int:
    if not paths:
        print("usage: python pytest_shard.py TIMES.json ... > tests/shard_weights.json", file=sys.stderr)
        return 2
    print(json.dumps(merge([json.loads(Path(p).read_text(encoding="utf-8")) for p in paths]), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
