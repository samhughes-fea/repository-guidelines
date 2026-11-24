# Repository guidelines

The development standard for the `samhughes-fea` tool repositories: how we plan,
write, test, document, review and release code. One place holds the rules; every
tool repository carries a synced copy.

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
| [`standards/`](standards/README.md) | The rulebook, one topic per file | Yes, to `docs/conventions/` |
| [`decisions/`](decisions/README.md) | Cross-repository decision records (G-0001, ...) | No; the standards carry the rules |
| `sync/` | Workflows, issue forms, PR template, base labels, community files | Yes, file by file |
| `repos.yml` | Each repository's profile and its own values | No |
| `template/` | Skeleton for a new tool repository | No (used to create one) |
| `private/` | Notes that must never leave this repository | Never |

`sync/`, `repos.yml`, `template/` and the sync and audit workflows arrive in the
next pull requests.

## Public and private

This repository is private, but **everything under `standards/` and `sync/` is
published** the moment it is synced into a public repository. Write it as public
text: no confidential project names, no private data, no links into this
repository (a public reader gets a 404). Anything that must stay private goes in
`private/`.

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
