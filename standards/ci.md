# Continuous integration

CI runs the same checks as `CONTRIBUTING.md`, so a contributor can predict the
result before pushing.

## Workflows

| Workflow | When | Does | Profile | Source |
|---|---|---|---|---|
| `pr-title.yml` | PR opened or edited | Conventional Commit title with an allowed scope | all | synced |
| `label-sync.yml` | label files change on `main` | apply label files, delete strays | all | synced |
| `release.yml` | push to `main`, manual | tag and release on a release commit ([releasing](releasing.md)) | python-package | synced |
| `codeql.yml` | push, PR, weekly | code scanning | python-package | synced |
| `pytest.yml` | push to `main`, every PR, nightly | the test suite on the Python matrix, in the fast lane on PRs (below) | python-package | synced |
| `tests.yml` | push to `main`, every PR | lint, type check, build sdist and wheel, core install, examples, consumers | python-package | local |
| `docs.yml` | push to `main`, PRs | `sphinx-build -W`, link check, deploy to Pages from `main` | python-package with a docs site | local |
| `tool-drift.yml` | weekly | lint and type check with the newest ruff and mypy, not blocking | python-package | local |
| data checks | push, PR | catalogue schema and file checks | data-repo | local |

Synced workflows are thin callers: each runs the matching
`reusable-<name>.yml` from the guidelines repository's `.github/workflows/`,
pinned to a full commit SHA that the sync moves, and passes the repository's
values ([repo-profile](repo-profile.md)) as inputs.
They carry a header naming the standard's version; do not edit them in place. Local workflows hold the
checks that differ by repository (examples, builds, consumers); they keep the job
names below and follow the hygiene rules. The test suite's system packages and
install commands are `tests` values in `repos.yml`, so the suite itself is shared.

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
- Coverage is measured on the newest Python version, in whichever lane runs.

Why: in late 2026 a pull request waited 10 to 35 minutes, almost all of it in a
few dozen long numerical tests; installs took under a minute.

## Required checks

`main`'s ruleset requires these checks, by name: `conventional / conventional`
(PR title; a called workflow's checks are named caller job / called job),
`tests / result` from `pytest.yml` (one check, because the matrix differs between
lanes), `core-install` and `examples` from `tests.yml`, and the docs
`build` where there is a docs site. A repository adds its own (for example
`consumers`) in its ruleset.

## Workflow hygiene

- **Pin actions by commit SHA**, with the version in a comment:
  `uses: owner/action@<sha> # v1.2.3`. GitHub's own `actions/*` may use a major
  tag. Dependabot keeps both current.
- **Least privilege.** Each workflow starts with `permissions:` at the narrowest
  level (`contents: read`); a job asks for more only where it writes.
- **No secrets in pull request workflows** from forks; never use
  `pull_request_target` to run PR code.
- **Concurrency.** Cancel superseded runs on a PR branch
  (`concurrency: ${{ github.workflow }}-${{ github.ref }}`,
  `cancel-in-progress: true`); never on `main` release runs.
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
