# G-0014. The test suite is a shared workflow with a pull request fast lane

**Decision.** Each python-package repository runs its test suite through the
synced `pytest.yml`, which calls the shared `reusable-pytest.yml` with the
repository's `python` and `tests` values from `repos.yml`. A pull request runs
the tests not marked `slow`, in parallel, on the oldest and newest Python
version. A push to `main`, a nightly schedule, a manual run and a pull request
labelled `full-ci` run every test on every version. The one required check is
`tests / result`.

**Why.** Measured in December 2026, pull request CI took about 36 minutes in the
geometry kernel, 35 in 1d-fem, 13 in shell-fem and 9 in the section model, and
under a minute elsewhere. Almost all of it was test execution, mostly a few dozen
long numerical tests and suites run in one process; installs took under a
minute. Each repository's `tests.yml` had drifted, and only one used the `slow`
marker the testing standard already allowed. One shared workflow puts the fix in
every repository at once and keeps it there.

**Follows.** The `pytest` job leaves each repository's `tests.yml`, which keeps
lint, examples, builds, core install and consumers. A repository marks tests
over about 5 s `slow` and makes its suite pass under `pytest-xdist`. The required
check changes from each `pytest (x.y)` to `tests / result`. The `full-ci` label is
shared. Adds the test suite to the shared workflows of
[G-0012](G-0012-link-the-standard-call-shared-workflows.md), pinned as
[G-0013](G-0013-pin-shared-workflows.md) says.
