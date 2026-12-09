# GitHub settings

Settings that files cannot carry. The maintainer sets them once per repository;
the guidelines repository's audit workflow checks them and opens an issue on
drift. The same audit reports two rules that only show after a merge: a
repository with no bug log page, and pull requests merged without a linked issue
([workflow](workflow.md#1-issue)).

## General

| Setting | Value |
|---|---|
| Features | Issues on; Projects on; Wiki **off**; Discussions off unless needed |
| Pull requests | Squash merging only (merge commits and rebase merging off); default commit message **Pull request title and description** |
| | Always suggest updating pull request branches: on |
| | Allow auto-merge: on |
| | Automatically delete head branches: on |
| Default branch | `main` |

The squash commit message must not be "Default message": that copies every
branch commit's message, trailers included, into `main`, past the
[authorship](commits.md#authorship) check on the pull request body.

## Rulesets

**`main`** (branch ruleset, target the default branch):

- Restrict deletions; block force pushes; require linear history.
- Require a pull request before merging; required approvals **0** while the
  maintainer is the only one (GitHub does not count an author's own approval);
  dismiss stale approvals on new commits; require conversation resolution;
  allowed merge methods: **Squash** only.
- Require status checks to pass, with "require branches to be up to date"; the
  checks are listed in [ci](ci.md#required-checks). Add a check only once it
  has run in the repository, or GitHub cannot find it by name.
- Set each required check's source to **any source**. GitHub sets a new
  required check to the app that last reported it (GitHub Actions), and then a
  commit status from the maintainer cannot meet it; the
  [local fallback](ci.md#when-actions-cannot-run) needs `tests / result` to
  accept one.
- Bypass: the Repository admin role, mode "For pull requests only", for
  emergencies; nobody pushes straight to `main`.

**`v*` tags** (tag ruleset; in this repository, every release tag pattern:
`standard-v*`, `contracts-v*`, `graph-v*`, `doc-v*`, `generator-v*`):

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
| Fork pull request workflows | Require approval for first-time contributors |

Leave "create and approve" off: it is one setting, and an approval by Actions
could satisfy the review a ruleset requires. A workflow that opens pull requests
(the documentation audit, for one) gets its own token as a secret instead: a
GitHub App token, or a fine-grained token with Contents and Pull requests write
on that repository only ([data-and-security](data-and-security.md#secrets)). The
documentation audit reads it from the `DOC_AUDIT_TOKEN` repository secret; without
it the audit pushes its findings branch and links it, and a person opens the pull
request.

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
