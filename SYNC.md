# Sync platform

How the shared standard in `standards/` and `sync/` reaches the tool repositories.
This was the repository README before the framework rebuild described in
[START_HERE.md](START_HERE.md). The sync keeps running until the generator takes
over its job ([G-0019](decisions/G-0019-generator-is-the-delivery-path.md)); the
steps are in [ROADMAP.md](ROADMAP.md#converging-the-sync-and-the-generator).

The repositories it reaches, their profiles and their values are listed once,
in [`repos.yml`](repos.yml).

## What is here

| Path | Holds | Synced into repos |
|---|---|---|
| [`standards/`](standards/README.md) | The rulebook, one topic per file | No; tool repositories link here |
| [`decisions/`](decisions/README.md) | Cross-repository decision records (G-0001, ...) | No; the standards carry the rules |
| `.github/workflows/reusable-*.yml` | The shared workflows: PR title, label sync, CodeQL, release | No; each repository calls them |
| `shared/` | Files the shared workflows read at run time (shared labels and the script that adds a repository's own) | No |
| [`sync/`](sync/README.md) | Thin workflow callers, issue forms, PR template, Dependabot, community files, the `AGENTS.md` and `SECURITY.md` blocks, and the import line in `CLAUDE.md` (written by `scripts/render.py`) | Yes, file by file |
| `repos.yml` | Each repository's profile and its own values, its scopes and labels included | Rendered into the synced files |

A tool repository carries only what GitHub must find in it; see
[repo-profile](standards/repo-profile.md) and
[G-0012](decisions/G-0012-link-the-standard-call-shared-workflows.md).

## Sync and audit

| Workflow | Does |
|---|---|
| `sync` | Renders each repository's files with `scripts/render.py`. A dry run (the default) writes each diff to the run summary; applying opens or updates one pull request per repository on the branch `standard/sync`. |
| `audit` | Weekly: checks each repository's settings with `scripts/audit.py` and keeps one issue, "Repository settings audit", up to date. |
| `checks` | This repository's tests, workflow lint and link check. |

Try a render locally against a checkout:

```bash
pip install -r requirements.txt
python scripts/render.py --repo shell-fem --target ../shell-fem --check   # list what would change
python scripts/render.py --repo shell-fem --target ../shell-fem           # write it
```

### Sync token

Both workflows act on other repositories, which `GITHUB_TOKEN` cannot do. The
maintainer creates a fine-grained personal access token (Settings > Developer
settings > Fine-grained tokens):

- Resource owner: the maintainer's account. Repository access: only the tool
  repositories listed in `repos.yml`.
- Permissions: **Contents** read and write, **Pull requests** read and write,
  **Workflows** read and write (the sync changes `.github/workflows/`, and GitHub
  refuses such a push without it), **Issues** read and write (label and assignee
  on the sync pull request), **Administration** read (rulesets and settings, for
  the audit), **Pages** read, **Variables** read and **Secrets** read (the
  audit compares them with the workflows; GitHub returns secret names only),
  **Metadata** read (automatic).
- An expiry date (at most a year); renew it before then.

Save it in this repository as the Actions secret `SYNC_TOKEN`. Until
`SYNC_TOKEN` exists, `sync` only does dry runs and `audit` stops with a notice.
A repository the token cannot reach is skipped with a warning in the run summary.
To have every merge to `main` open sync pull requests, also set the repository
variable `SYNC_APPLY` to `true`; otherwise apply a sync by hand from
**Actions > sync > Run workflow** with "apply" ticked.

## Everything here is public

This repository is public, and everything under `sync/` is also copied into the
tool repositories. Write every file as public text: no confidential project
names, no private data, no credentials. Synced text links into this repository
by full URL (`@@guide_url@@`), because a relative link would resolve against the
tool repository it lands in. Notes that must stay private do not belong in this
repository at all.

## How a rule changes

1. Open an issue here, or a pull request for a small change.
2. Change the standard (and the synced file, if any) in one pull request with a
   Conventional Commit title. A lasting choice gets a decision record.
3. Add a line to [CHANGELOG.md](CHANGELOG.md) under the next version.
4. After merge, the sync workflow opens one pull request in each repository whose
   synced files changed; each runs that repository's CI and is merged there. A
   change to a standard page needs no sync, because repositories link to it. A
   change to a shared workflow or `shared/` moves the commit the callers pin
   ([G-0013](decisions/G-0013-pin-shared-workflows.md)), so it reaches each
   repository as a sync pull request.

A rule that only one repository needs does not belong here: it goes in that
repository's `AGENTS.md`, `SCOPE.md` or its own `docs/decisions/`.

## Reading order

Agents and people new to the tools: [principles](standards/principles.md), then
[agents](standards/agents.md), [workflow](standards/workflow.md) and
[commits](standards/commits.md). The [standards index](standards/README.md) lists
the rest.
