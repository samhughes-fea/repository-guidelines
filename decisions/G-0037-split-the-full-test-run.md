# G-0037. The shared test workflow can split a full run over parallel jobs

**Decision.** A `tests` value in `repos.yml`, `test-shards`, amends
[G-0014](G-0014-shared-test-workflow.md) and
[G-0029](G-0029-gate-python-and-own-tests-workflow.md). A full run then splits each
Python version's tests, by whole test files, over that many parallel jobs. It is 1 by
default, which runs as before. The fast lane is not split, and `tests / result` stays the one
required check. The split is made by a pytest plugin kept here, not by code in each
repository.

**Why.** The maintainer asked for it (2026-12-29): anisotropic-section-model's
full run on Python 3.12 was stopped at the 90-minute limit with no failed test, so
its `full-ci` pull requests could not pass. G-0029 said that the splitting moves
into the shared workflow once a second repository needs it.

**Follows.** [ci](../standards/ci.md#splitting-the-full-run) owns the rules.
anisotropic-section-model runs in 3 parts; the other repositories run as before.
implicit-geometry-kernel keeps its own workflow for now, as it also holds each of its
packages to a coverage floor, which the shared workflow does not do.
