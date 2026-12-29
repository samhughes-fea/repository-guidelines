# Continuous integration

CI runs the same checks as `CONTRIBUTING.md`, so a contributor can predict the
result before pushing.

## Workflows

| Workflow | When | Does | Profile | Source |
|---|---|---|---|---|
| `pr-title.yml` | PR opened, edited, synchronised or relabelled | delete the lines agent tooling adds to the body, then check the Conventional Commit title with an allowed scope, the owner as only author, one type label, a bug log change on a `bug` pull request, a linked issue ([commits](commits.md#authorship)) | all | synced |
| `label-sync.yml` | label files change on `main` | apply label files, delete strays | all | synced |
| `release.yml` | push to `main`, manual | tag and release on a release commit ([releasing](releasing.md)) | python-package | synced |
| `codeql.yml` | push, PR, weekly | code scanning | python-package | synced |
| `tests.yml` | push to `main`, every PR, nightly | lint, type check, tests on the Python matrix (fast lane on PRs, below), build and core install, examples | python-package | synced |
| `api.yml` | push to `main`, every PR | every directory's names against their record and against `main`, and the imports past a door ([api-stability](api-stability.md#checks)) | python-package with an `api` value | synced |
| `rules.yml` | push to `main`, every PR | the [rule checks](#rule-checks) below | python-package | synced |
| `docs.yml` | push to `main`, PRs | `sphinx-build -W`, link check, deploy to Pages from `main` | python-package with a docs site | local |
| `tool-drift.yml` | weekly | lint and type check with the newest ruff and mypy, not blocking | python-package | local |
| data checks | push, PR | catalogue schema and file checks | data-repo | local |

The profile column follows the [repository type](repo-types.md): tools and
orchestrators are `python-package`, databases `data-repo`.

Synced workflows are thin callers: each runs the matching
`reusable-<name>.yml` from the guidelines repository's `.github/workflows/`,
pinned to a full commit SHA that the sync moves, and passes the repository's
values ([repo-profile](repo-profile.md)) as inputs.
They carry a header naming the standard's version; do not edit them in place. Local workflows hold only
checks one repository needs (`docs.yml`, `consumers`, `tool-drift.yml`) and follow
the hygiene rules.

## The standard checks

`tests.yml` runs the same commands in every repository; only the environment
differs, and that is the `tests` values in `repos.yml` ([repo-profile](repo-profile.md)).
A repository meets these conventions so the commands work unchanged:

| Job | Runs | The repository provides |
|---|---|---|
| `lint` | `pip install -r requirements/lint.txt`, `ruff check .`, `mypy` | `requirements/lint.txt` with ruff, mypy and whatever mypy needs to import; ruff and mypy settings in `pyproject.toml` |
| `pytest` | `pytest -n auto`, in the lane below; coverage on a full run, on the newest Python it tests, held to the `coverage-floor`; in `test-shards` parallel jobs per version on a full run ([below](#splitting-the-full-run)) | a `dev` extra with the test dependencies; `testpaths` in `pyproject.toml` |
| `core-install` | build sdist and wheel, `twine check`, install the wheel alone, import every module | runtime dependencies complete in `pyproject.toml` |
| `examples` | `python examples/run_all.py`, with `EXAMPLES_LANE` set to `fast` or `full`, in `examples-shards` parallel jobs | that script, if the repository has examples; it may leave out slow examples in the fast lane and, when sharded, runs only its share ([testing](testing.md#examples)) |

Every job installs the `system-packages` and runs `setup` first, so a dependency
not on PyPI is installed the same way everywhere.

### A tests workflow of its own

A repository whose suite is too long for one machine may keep its own `tests.yml`,
with `tests.own-workflow: true` in `repos.yml`; the sync then leaves that file alone
([G-0029](../decisions/G-0029-gate-python-and-own-tests-workflow.md)). It runs the
same checks, keeps a fast lane, runs every test on `main` and every declared Python
version nightly, and its ruleset requires its own job names instead of
`tests / result`. Length alone is no longer a reason to keep one: the shared
workflow can [split the full run](#splitting-the-full-run).

## Pull request fast lane

A pull request waits only for the tests that find most breakages; the rest run
before a release can be cut.

| Run | Tests | Python |
|---|---|---|
| pull request | not marked `slow`, without coverage | oldest and newest in `python` |
| pull request labelled `full-ci` | all | every version |
| push to `main` | all | every version |
| nightly, manual | all | every version |

A repository may set `tests.gate-python` in `repos.yml`: a pull request and a push
to `main` then run on those versions only, and the others run nightly, by hand and
with `full-ci`. Why: a failure on one version only is rare, and a slow suite should
not make every change wait for it. The nightly run still tests every version the
package declares. Every repository of the suite sets it to Python 3.11
([G-0030](../decisions/G-0030-one-maths-thread-per-test-worker.md)).

- Mark a test `slow` when it takes over about 5 s ([testing](testing.md)); the
  `--durations` table in each run's log shows the candidates. A repository with many lists them in
  `tests/slow_tests.txt`, which its `tests/conftest.py` reads.
- Tests must pass in any order and in parallel. A test that cannot is fixed, not
  run alone.
- A red nightly or `main` run is fixed before anything else merges, as for any
  red `main`. Label a risky pull request `full-ci` to run everything before merge.
- A `consumers` job runs each consumer's fast lane on pull requests and its full
  suite on `main`.

Why: in late 2026 a pull request waited 10 to 35 minutes, almost all of it in a
few dozen long numerical tests; installs took under a minute.

### Splitting the full run

When a full run nears the job's 90-minute limit, split it rather than raise the limit:
set `tests.test-shards` in `repos.yml`, and each Python version's tests run in that
many parallel jobs ([G-0037](../decisions/G-0037-split-the-full-test-run.md)). The fast
lane stays one job, and `tests / result` stays the one required check: it passes only
when every part does.

- [`shared/pytest_shard.py`](../shared/pytest_shard.py) makes the split, so the repository
  needs no code for it. Each test file runs whole in one part, and every test runs in
  exactly one.
- Commit `tests/shard_weights.json`, the seconds each test file takes, so that the parts
  finish together. Without it every file counts the same. To make or refresh it, download the
  `test-shard-<python>-<part>` artifacts of one full run and merge their times:
  `python shared/pytest_shard.py times-1.json times-2.json ... > tests/shard_weights.json`.
  A stale file only makes one part longer; it never leaves a test out.
- A `coverage` job adds the parts' coverage together and holds the total to the
  `coverage-floor`.
- Use as few parts as keep each under about 45 minutes. Why: all the repositories share one
  account's runners, so every extra job can make another repository's pull request wait.

## Rule checks

`rules.yml` checks rules of this standard that need no installed package
([G-0034](../decisions/G-0034-shared-rule-checks.md)).

| Check | Reports |
|---|---|
| `rules / blade-results` | numbers for a published blade that do not say where they come from ([data-and-security](data-and-security.md#numbers-for-published-blades)) |
| `rules / bug-log-fields` | on a pull request, a new bug log entry that leaves out a required field ([documentation](documentation.md#bug-and-feature-logs)) |
| `rules / downstream-names` | a name of a downstream project in `src/` or `tests/` ([architecture](architecture.md#across-the-suite)) |

`checks` in `repos.yml` sets each to `warn` or `block`, for every repository at once.
A new check starts at `warn`: it lists what it finds and passes. When every
repository passes, one pull request sets it to `block`, the sync carries that out,
and the maintainer adds it to the rulesets. Why: a check that fails from its first day
would stop unrelated work in every repository that has old problems.

## Required checks

`main`'s ruleset requires these checks, by name: `conventional / conventional`
(PR title; a called workflow's checks are named caller job / called job),
`conventional / authorship` (the owner is the only author,
[commits](commits.md#authorship)), `tests / result` (every standard check; one
name, because the matrix differs between lanes), `private-words / scan` in a
public repository ([data-and-security](data-and-security.md#the-private-words-check)),
the docs `build` where there is a docs site, and `api / public-names` where the
repository has an `api` value. A repository that does not run
the shared `tests.yml` requires its own test jobs by name instead of
`tests / result`. A repository adds its own (for example
`consumers`) in its ruleset. `conventional / labels` (one type label, [labels](labels.md)) and
`conventional / bug-log` (a `bug` pull request changes the bug log,
[documentation](documentation.md#bug-and-feature-logs)) and
`conventional / issue` (the body links an issue, [workflow](workflow.md#1-issue))
run on every pull request and are required once the maintainer adds them to the
ruleset.

The required checks accept a status from any source, not only from GitHub
Actions, so that the fallback below can meet `tests / result`
([github-settings](github-settings.md#rulesets)).

## When Actions cannot run

If GitHub Actions cannot run a pull request's `tests` workflow (an Actions
outage, or the account is out of minutes), the maintainer may meet
`tests / result` from a local run instead
([G-0027](../decisions/G-0027-local-tests-result-fallback.md)):

1. Check out the pull request's head commit, with nothing changed, in the tool
   repository: `git fetch origin pull/<n>/head && git checkout --detach FETCH_HEAD`.
2. From the guidelines repository, with the tool repository's environment
   active and a token that can write commit statuses in `GH_TOKEN`:
   `python scripts/local_result.py --repo-dir ../<repo> --pr <n>`.

The script runs the whole suite (`pytest`, slow tests included, `-n auto` where
`pytest-xdist` is installed). If every test passes and the maintainer confirms,
it posts a commit status `tests / result` = success on that commit; it never
posts a failure. It refuses a checkout that is not the clean head commit, a
pull request that is not open, and a commit on which Actions already reported
`tests / result` as failed: the fallback replaces a run that cannot happen, it
does not overrule one that failed. `--dry-run` runs the tests and posts nothing.

Build the environment the way CI does: a fresh virtual environment with the
repository's `requirements/` files, its `dev` extra and `pytest-xdist`, and pass
its interpreter with `--python`. CI installs the `system-packages` from
`repos.yml` with apt; on another system, install their equivalent first (for
GEOS, `pip install shapely`, whose wheel bundles it). On Windows set
`PYTHONUTF8=1`, so files are read as UTF-8 as on CI's Linux runners. A test that
fails only locally is an environment gap to fix, not a reason to skip it.

The local run is narrower than CI: one Python, the maintainer's environment, and
no lint, type check, wheel install or examples. Use it only when Actions cannot
run, say so in the pull request, and let the next run on `main` (or the nightly)
check the rest. Only the maintainer posts it; an agent asks first.

The token is fine-grained, on the tool repositories only, with Commit statuses
read and write, Pull requests read, Checks read and Contents read, and an expiry
([data-and-security](data-and-security.md#secrets)).

## Workflow hygiene

- **Pin actions by commit SHA**, with the version in a comment:
  `uses: owner/action@<sha> # v1.2.3`. GitHub's own `actions/*` may use a major
  tag. Dependabot keeps both current.
- **Least privilege.** Each workflow starts with `permissions:` at the narrowest
  level (`contents: read`); a job asks for more only where it writes.
- **No secrets in pull request workflows** from forks; never use
  `pull_request_target` to run PR code.
- **Concurrency.** Cancel superseded runs on a pull request branch, never on
  `main`, where every push must finish (a release run among them):
  `group: ${{ github.workflow }}-${{ github.ref }}` with
  `cancel-in-progress: ${{ github.ref != 'refs/heads/main' }}`. A workflow that also runs
  on a schedule gives those runs a group of their own. Why: GitHub keeps one waiting run
  per group, so a push to `main` replaces a nightly run that waits.
- **Timeouts.** Every job sets `timeout-minutes`.
- **Caching.** `actions/setup-python` with `cache: pip`.
- **Parallel tests.** `pytest -n auto --dist worksteal` (`pytest-xdist`) wherever
  tests run, with `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS` and `MKL_NUM_THREADS`
  set to 1. Why: each worker's maths library otherwise starts a thread per core, and
  the workers slow each other down several times over; set the same locally. A suite
  whose tests share an expensive fixture sets `tests.dist: loadgroup` and marks them
  with one `xdist_group`, so one worker builds it once.
- **Sibling pins in one file.** A sibling package that is not on PyPI is pinned
  once, in the repository's `requirements/*.txt`. Its workflows, its `tests.setup`
  in `repos.yml` and any other repository's check that installs it (the kernel's
  consumer check) install that file and repeat no pin. A check that runs other
  repositories' tests lists them in a committed file (the kernel's
  `.github/consumers.json`), never in a repository variable. Keep the kernel in a file
  of its own (`requirements/geometry.txt`), so the kernel's consumer check can
  install the rest over its own checkout. A pin at a release meets the floor
  `pyproject.toml` declares; the [audit](github-settings.md) checks it. Why: a
  copied pin goes stale unseen, as the kernel's copy of the section model's did.
- **Linters pinned.** ruff and mypy versions are pinned in `requirements/`;
  `tool-drift.yml` reports new releases instead of Dependabot bumping them,
  because a new rule set is a deliberate change.

## Dependabot

Monthly, grouped: one pull request for GitHub Actions, one for Python
requirements, labelled `dependencies`, titled `build(deps): ...`. Security
updates are on and arrive as soon as an advisory is published.

## Failures

- A red `main` is fixed before anything else merges.
- A flaky test is fixed or marked with an issue link; it is never skipped silently
  or retried in a loop to get green.
- After a failure, re-run only what failed while fixing it.
