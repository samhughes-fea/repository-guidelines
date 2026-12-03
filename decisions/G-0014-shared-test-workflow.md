# G-0014. One shared test workflow, with a pull request fast lane

**Decision.** Every python-package repository runs the same checks through the
synced `tests.yml`, which calls the shared `reusable-tests.yml`: lint and type
check, the test suite, build and core install, and the examples, with the same
commands everywhere. Only the environment varies (Python versions, system
packages, dependencies not on PyPI, the install command), given as the
repository's `tests` values in `repos.yml`. A pull request runs the tests not
marked `slow`, in parallel, on the oldest and newest Python version; a push to
`main`, a nightly schedule, a manual run and a pull request labelled `full-ci`
run everything. The one required check is `tests / result`.

**Why.** The maintainer asked for the test CI to be standardised (2026-12-03).
Each repository's `tests.yml` had drifted: different job names, lint inside or
outside the test job, examples in one job or a matrix, core install in three
different forms, and the `slow` marker used in one repository only. Pull request
CI took up to 36 minutes, almost all of it in a few dozen long tests run in one
process; installs took under a minute.

**Follows.** A repository's own `tests.yml` is replaced by the synced one; checks
only it needs (consumers, docs, tool drift) move to workflows of their own. Each
repository meets the conventions in [ci](../standards/ci.md#the-standard-checks)
(`requirements/lint.txt`, `examples/run_all.py`, a `dev` extra), marks tests over
about 5 s `slow` and makes its suite pass under `pytest-xdist`. The required
checks change to `tests / result`. Adds the test suite to the shared workflows of
[G-0012](G-0012-link-the-standard-call-shared-workflows.md), pinned as
[G-0013](G-0013-pin-shared-workflows.md) says.
