# Sync platform

How the shared standard in `standards/` and `sync/` reaches the tool repositories.
This was the repository README before the framework rebuild described in
[START_HERE.md](START_HERE.md); the sync keeps running alongside the framework until
the generator (Phase 6) can take over its job.

| Repository | Profile |
|---|---|
| implicit-geometry-kernel | python-package |
| laminate-constitutive-model | python-package |
| shell-fem | python-package |
| anisotropic-section-model | python-package |
| 1d-fem | python-package |
| reference-blades | data-repo |

## What is here

| Path | Holds | Synced into repos |
|---|---|---|
| [`standards/`](standards/README.md) | The rulebook, one topic per file | Yes, to `docs/conventions/standard/` |
| [`decisions/`](decisions/README.md) | Cross-repository decision records (G-0001, ...) | No; the standards carry the rules |
| `sync/` | Workflows, issue forms, PR template, base labels, community files | Yes, file by file |
| `repos.yml` | Each repository's profile and its own values | No |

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
  the audit), **Pages** read, **Metadata** read (automatic).
- An expiry date (at most a year); renew it before then.

Save it in this repository as the Actions secret `SYNC_TOKEN`. Until
`SYNC_TOKEN` exists, `sync` only does dry runs and `audit` stops with a notice.
A repository the token cannot reach is skipped with a warning in the run summary.
To have every merge to `main` open sync pull requests, also set the repository
variable `SYNC_APPLY` to `true`; otherwise apply a sync by hand from
**Actions > sync > Run workflow** with "apply" ticked.

### Private tool repositories

Some tool repositories hold sensitive data and must stay private. Mark each one
`private: true` in `repos.yml` **before** granting `SYNC_TOKEN` access to it.
This repository's run logs, summaries and issues are public, so for such a
repository:

- `sync` writes only "changed" or "up to date" to the run summary: no file list,
  no diff, no pull request link. The sync pull request itself, with its diff, is
  opened in the private repository.
- `audit` leaves it out of the report and the public "Repository settings audit"
  issue; check its settings by hand.

Nothing flows from a tool repository back into this one: the sync only writes
into the tool repository. Its name is still listed in `repos.yml` and appears in
run logs.

## Everything here is public

This repository is public, and everything under `standards/` and `sync/` is also
copied into the tool repositories. Write every file as public text: no
confidential project names, no private data, no credentials. Synced text links
to other synced files, not into this repository, because a relative link resolves
against the tool repository it lands in. Notes that must stay private do not
belong in this repository at all.

## How a rule changes

1. Open an issue here, or a pull request for a small change.
2. Change the standard (and the synced file, if any) in one pull request with a
   Conventional Commit title. A lasting choice gets a decision record.
3. Add a line to [CHANGELOG.md](CHANGELOG.md) under the next version.
4. After merge, the sync workflow opens one pull request in each repository; each
   runs that repository's CI and is merged there.

A rule that only one repository needs does not belong here: it goes in that
repository's `AGENTS.md`, `SCOPE.md` or its own `docs/decisions/`.

## Reading order

Agents and people new to the tools: [principles](standards/principles.md), then
[agents](standards/agents.md), [workflow](standards/workflow.md) and
[commits](standards/commits.md). The [standards index](standards/README.md) lists
the rest.
