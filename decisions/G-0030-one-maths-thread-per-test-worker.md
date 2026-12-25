# G-0030. Test workers get one maths thread each, and every repository gates on Python 3.11

**Decision.** The shared `pytest` job amends
[G-0014](G-0014-shared-test-workflow.md) in four ways. Each `pytest-xdist` worker
runs with one maths thread. Tests are handed out with `--dist worksteal`, or the
`--dist` a repository names in `tests.dist`. Coverage is measured on full runs only.
A full run passes an empty `-m`, so it holds every test whatever the repository's
`addopts` say. Every repository in `repos.yml` that runs the shared workflow sets
`gate-python` ([G-0029](G-0029-gate-python-and-own-tests-workflow.md)) to 3.11.

**Why.** The maintainer asked for the geometry kernel's CI speed-ups in every tool
repository (2026-12-25). Most of the kernel's gain came from the one maths thread:
four workers each starting a thread per core compete for the same four cores. The
same change alone took anisotropic-section-model's whole suite on 3.11 from 58 to 79
minutes to 19, with one test going from 19 minutes to under three. Fewer jobs per
pull request also shorten the queue: the repositories share one account's runners.

**Follows.** [ci](../standards/ci.md#pull-request-fast-lane) owns the rules. A failure
on another Python version shows in the nightly run. A pull request no longer reports
coverage; label it `full-ci` to see it.
