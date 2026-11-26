# Charter

## What this repository is

Six parts, each a top-level directory that can be split out on its own
(`git subtree split`):

| Part | Directory | Holds |
|---|---|---|
| Framework | `framework/` | The contracts: JSON schemas, loop shapes, validators, compatibility and versioning policy. Published as `@devloop/contracts`. |
| Conventions | `conventions/` | One folder per domain: the rules, their rationale, the finding taxonomy and a worked example. |
| Machinery | `machinery/` | The graph substrate and, per domain, the detectors, judges and actions that run a convention. |
| Manifest | `manifest/` | Release sets: one tested, coherent combination of contract and domain versions. |
| Generator | `generator/` | The CLI that scaffolds and updates consumer repositories from `adopters/`. |
| Adopters | `adopters/` | The templates a consumer is generated from. |

## What this repository is not

- **Operational substrate.** Rulesets, environments, OIDC trust, secrets and
  organisation-level settings belong to `platform-infra`
  ([boundary](out-of-scope/platform-infra.md)).
- **A home for consumer-side artifacts.** A consumer's `.docs-policy.yml`,
  `.github/agents/*.md` and `uses:` workflow stubs are generated into the consumer and
  live there.
- **A store of other repositories' findings.** `findings/` holds this repository's own
  findings only; each consumer keeps its own.
- **A dashboard.** No UI or web surface. Scorecards are data that conform to
  `scorecard/v1.json`.

## Stop rule

> No new domain until (a) all consumers query `graph@` instead of extracting, (b) all correctness gates route through `testing@`, (c) the scorecard has produced at least one data-backed decision, and (d) one real project has completed a full module iteration across all six domains.

## Split triggers

- Split `framework/` into `devloop-contracts` when it is adopted outside this
  organisation without the conventions.
- Split `machinery-<domain>` when a domain needs a release cadence more than three
  times different from the rest.
- Split `conventions-<domain>` when a domain gains a distinct owner.

The import-lint (rule 11 in [START_HERE.md](START_HERE.md)) keeps each split cheap:
`machinery/x` imports nothing from `machinery/y` or `conventions/y`, and everything
reaches the contracts through the `@devloop/contracts` package name, never a relative
path.

## Boundary with platform-infra

This repository may **read** platform settings to report on them, and may **document**
what a consumer needs from its platform. It never **creates or changes** them: no
ruleset, environment, OIDC trust, deploy key, secret or organisation setting is
scaffolded by the generator or shipped in `adopters/`. Where a convention needs one,
the convention says so and stops. Details and the current exceptions are in
[out-of-scope/platform-infra.md](out-of-scope/platform-infra.md).
