# Continuous integration

CI runs the same checks as `CONTRIBUTING.md`, so a contributor can predict the
result before pushing.

## Workflows

| Workflow | When | Does | Profile |
|---|---|---|---|
| `tests.yml` | push to `main`, every PR | lint, type check, tests on the Python matrix, build sdist and wheel, core install, examples | python-package |
| `docs.yml` | push to `main`, PRs touching docs | `sphinx-build -W`, link check, deploy to Pages from `main` | python-package |
| `release.yml` | push to `main`, manual | tag and release on a release commit ([releasing](releasing.md)) | python-package |
| `pr-title.yml` | PR opened or edited | Conventional Commit title with an allowed scope | all |
| `label-sync.yml` | label files change on `main` | apply label files, delete strays | all |
| `codeql.yml` | push, PR, weekly | code scanning | python-package |
| `tool-drift.yml` | monthly | open an issue when a pinned linter or type checker has a new release | python-package |
| `data-checks.yml` | push, PR | catalogue schema and file checks | data-repo |

Synced workflows carry a header naming the standard's version. Do not edit them
in place; change them here. Repository-only workflows (for example a consumer
matrix) are fine and stay local.

## Required checks

`main`'s ruleset requires, by job name: the `pytest` matrix, `core-install`,
`examples`, `docs` and `pr-title`. A repository adds its own (for example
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
