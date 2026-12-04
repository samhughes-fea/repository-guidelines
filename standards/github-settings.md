# GitHub settings

Settings that files cannot carry. The maintainer sets them once per repository;
the guidelines repository's audit workflow checks them and opens an issue on
drift.

## General

| Setting | Value |
|---|---|
| Features | Issues on; Projects on; Wiki **off**; Discussions off unless needed |
| Pull requests | Squash merging only; default commit message **Pull request title and description** |
| | Always suggest updating pull request branches: on |
| | Allow auto-merge: on |
| | Automatically delete head branches: on |
| Default branch | `main` |

## Rulesets

**`main`** (branch ruleset, target the default branch):

- Restrict deletions; block force pushes; require linear history.
- Require a pull request before merging; dismiss stale approvals on new commits;
  require conversation resolution.
- Require status checks to pass, with "require branches to be up to date"; the
  checks are listed in [ci](ci.md#required-checks).
- Bypass: the maintainer, for emergencies only.

**`v*` tags** (tag ruleset):

- Restrict updates and restrict deletions, so tags are permanent.
- If "restrict creations" is also set, GitHub Actions must be on the bypass list or
  `release.yml` cannot create tags.

Rulesets on **private** repositories need a paid plan (GitHub Pro for a personal
account). Without one, a private repository relies on the same rules by
convention and the audit report.

## Actions

| Setting | Value |
|---|---|
| Workflow permissions | Read repository contents (read-only `GITHUB_TOKEN`) |
| Allow Actions to create and approve pull requests | Off |

Leave "create and approve" off: it is one setting, and an approval by Actions
could satisfy the review a ruleset requires. A workflow that opens pull requests
(the documentation audit, for one) gets its own token as a secret instead: a
GitHub App token, or a fine-grained token with Contents and Pull requests write
on that repository only ([data-and-security](data-and-security.md#secrets)).
| Fork pull request workflows | Require approval for first-time contributors |

### Variables and secrets

- A repository variable is a switch the maintainer turns without a commit, such
  as `DOCS_PUBLISH`, and the header comment of the workflow that reads it says
  what it does. Why: a variable has no review and no history, so it holds nothing
  a change can break.
- A variable never holds a version pin, a package to install or a list of
  repositories. Pins live in the repository's requirements files, and a list a
  check needs (the kernel's consumers) is a committed file
  ([ci](ci.md#workflow-hygiene)).
- A secret holds one credential. Delete it once no workflow reads it, or once
  what it opens no longer needs it (a read token for repositories that are now
  public).
- The audit fails a variable or secret that no workflow reads, and a variable
  that holds a git pin or a JSON list.

## Environments

`pypi` (repositories with `pypi: true`): deployment from `main` and `v*` tags
only; the PyPI project trusts this repository's `release.yml`.

## Pages

Source: GitHub Actions (`docs.yml`). The site URL is in the repository's About box
and in `README.md`.

## Code security

| Feature | Setting |
|---|---|
| Dependency graph, Dependabot alerts, Dependabot security updates | On |
| Code scanning | CodeQL via `codeql.yml` |
| Secret scanning, push protection | On |
| Private vulnerability reporting | On |

Code scanning and secret scanning are free on public repositories only.

## About box

Description in one line, the Pages URL, and topics: `python` and the subject's
own terms.
