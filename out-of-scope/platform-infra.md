# platform-infra (out of scope)

`platform-infra` is the operational substrate a repository runs on. This repository
does not build it, now or later.

## Not built here

- Branch and tag rulesets, branch protection, required checks.
- Deployment environments and their protection rules.
- OIDC trust (`id-token: write`, cloud or registry trust policies).
- Secrets, variables, deploy keys, GitHub Apps.
- Organisation-level configuration: membership, teams, default permissions.

## What is allowed

- Reading those settings to report on them (a finding, an audit).
- Stating in a convention what a consumer needs from its platform, as text.

## Enforcement

The rule-9 check in `framework/src/rules/` fails if a template under `adopters/` or a
file the generator emits contains a ruleset, an `environment:` key, `id-token: write`
or an organisation-settings call.

## Known exceptions (pre-existing)

The older sync platform ([SYNC.md](../SYNC.md)) predates this boundary.
`sync/python-package/.github/workflows/release.yml` requests `id-token: write` and uses
the `pypi` environment for trusted publishing, and `scripts/audit.py` reads rulesets
(reading is allowed). The rule-9 check does not scan `sync/`; whether that workflow
moves to `platform-infra` is an open question in [BACKLOG.md](../BACKLOG.md).
