# Continuous integration

CI runs the same checks as `CONTRIBUTING.md`, so a contributor can predict the
result before pushing.

## Workflows

| Workflow | When | Does | Profile | Source |
|---|---|---|---|---|
| `pr-title.yml` | PR opened, edited, synchronised or relabelled | delete the lines agent tooling adds to the body, then check the Conventional Commit title with an allowed scope, the owner as only author, one type label ([commits](commits.md#authorship)) | all | synced |
| `label-sync.yml` | label files change on `main` | apply label files, delete strays | all | synced |
| `release.yml` | push to `main`, manual | tag and release on a release commit ([releasing](releasing.md)) | python-package | synced |
| `codeql.yml` | push, PR, weekly | code scanning | python-package | synced |
| `tests.yml` | push to `main`, every PR, nightly | lint, type check, tests on the Python matrix (fast lane on PRs, below), build and core install, examples | python-package | synced |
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
| `pytest` | `pytest -n auto`, in the lane below; coverage on the newest Python, held to the `coverage-floor` on a full run | a `dev` extra with the test dependencies; `testpaths` in `pyproject.toml` |
| `core-install` | build sdist and wheel, `twine check`, install the wheel alone, import every module | runtime dependencies complete in `pyproject.toml` |
| `examples` | `python examples/run_all.py` | that script, if the repository has examples ([testing](testing.md#examples)) |

Every job installs the `system-packages` and runs `setup` first, so a dependency
not on PyPI is installed the same way everywhere.

## Pull request fast lane

A pull request waits only for the tests that find most breakages; the rest run
before a release can be cut.

| Run | Tests | Python |
|---|---|---|
| pull request | not marked `slow`, in parallel (`pytest-xdist`, `-n auto`) | oldest and newest in `python` |
| pull request labelled `full-ci` | all | every version |
| push to `main`, nightly, manual | all | every version |

- Mark a test `slow` when it takes over about 5 s ([testing](testing.md)); the
  `--durations` table in each run's log shows the candidates.
- Tests must pass in any order and in parallel. A test that cannot is fixed, not
  run alone.
- A red nightly or `main` run is fixed before anything else merges, as for any
  red `main`. Label a risky pull request `full-ci` to run everything before merge.
- A `consumers` job runs each consumer's fast lane on pull requests and its full
  suite on `main`.

Why: in late 2026 a pull request waited 10 to 35 minutes, almost all of it in a
few dozen long numerical tests; installs took under a minute.

## Required checks

`main`'s ruleset requires these checks, by name: `conventional / conventional`
(PR title; a called workflow's checks are named caller job / called job),
`conventional / authorship` (the owner is the only author,
[commits](commits.md#authorship)), `tests / result` (every standard check; one
name, because the matrix differs between lanes), `private-words / scan` in a
public repository ([data-and-security](data-and-security.md#the-private-words-check)),
and the docs `build` where there is a docs site. Until a repository runs the
shared `tests.yml`, it requires its own test jobs by name instead of
`tests / result`. A repository adds its own (for example
`consumers`) in its ruleset. `conventional / labels` (one type label, [labels](labels.md)) and
`conventional / bug-log` (a `bug` pull request changes the bug log,
[documentation](documentation.md#bug-and-feature-logs)) run on every pull
request and are required once the maintainer adds them to the ruleset.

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
  `cancel-in-progress: ${{ github.ref != 'refs/heads/main' }}`.
- **Timeouts.** Every job sets `timeout-minutes`.
- **Caching.** `actions/setup-python` with `cache: pip`.
- **Parallel tests.** `pytest -n auto` (`pytest-xdist`) wherever tests run.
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
