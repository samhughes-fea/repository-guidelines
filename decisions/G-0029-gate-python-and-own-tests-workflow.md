# G-0029. A repository may gate on fewer Python versions, or keep its own tests workflow

**Decision.** Two `tests` values in `repos.yml` amend
[G-0014](G-0014-shared-test-workflow.md). `gate-python` names the Python versions
a pull request and a push to `main` test; the versions left out are tested
nightly, by hand and with `full-ci`. `own-workflow: true` lets a repository keep
its own `tests.yml`, which the sync then does not write. Both are off by default.

**Why.** The maintainer asked for it (2026-12-24): slow CI had become what held
development up, and Python 3.11 alone is enough before a merge. The geometry
kernel's pull requests waited over an hour for tests; split over machines, on one
version and without the slow mesh tests, they wait about seven minutes. The
shared workflow runs a version's tests on one machine and cannot do that, and a
sync would have replaced the kernel's file.

**Follows.** [ci](../standards/ci.md#pull-request-fast-lane) owns the rules.
implicit-geometry-kernel sets `own-workflow` and shell-fem `gate-python`; the other
repositories run as before. A failure on a version outside `gate-python` shows in
the nightly run, which is fixed before anything else merges, as any red nightly
run. If a second repository needs its tests split over machines, the splitting
moves into the shared workflow and `own-workflow` goes.
