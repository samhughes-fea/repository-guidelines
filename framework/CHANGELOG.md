# Changelog: framework

The `@devloop/contracts` package, released under `contracts-v*` tags
([VERSIONING.md](VERSIONING.md)), and the framework's repository plumbing that
has no package of its own: the brief, the manifest releases and the `release`,
`ci`, `self-check` and `manifest-compat` workflows. Each line ends with its pull
request. The prose standard has its own changelog, the root
[CHANGELOG.md](../CHANGELOG.md).

## Unreleased

- `release.yml`: a standard version dated in an earlier push whose
  `.github/workflows` has changed since is not pushed (GitHub refuses that push to
  `GITHUB_TOKEN`, which cannot hold the `workflows` permission); the run warns with
  the command for the maintainer and passes. One refused tag no longer stops the
  others. Draft manifest `2027-q3` pins generator 0.1.3 (#43).
- Manifest `2027-q2` is released now that its four tags exist; draft `2027-q3`
  pins generator 0.1.2 (the `doc-audit` stub passes `DOC_AUDIT_TOKEN`) with the
  same contracts, graph and doc (#41).
- `provenance/v2.json` (`@devloop/contracts` 0.2.0): a provenance record names
  no author; the `tags` block (`co-authored-by`, `assisted-by`, `generated-by`,
  `reviewed-by`) is gone. v1 is unchanged and still validates as N-1. Migration:
  drop `tags` and set `schema_version` to `2.0.0`. Draft manifest `2027-q2` pins
  contracts 0.2.0, graph 0.1.1, doc 0.5.1 and generator 0.1.1 (#22).
- `release.yml` tags the generator (`generator-v*`) and the standard
  (`standard-v*`, from the dated headings of the root `CHANGELOG.md`, each on the
  commit that dated it); rule 12 accepts both prefixes, and each part keeps its
  own changelog (#24).
- Dogfood (Phase 7): this repository's own `.docs-policy.yml` (manifest
  `2027-q1`), its findings store `findings/` with twelve findings from the
  documentation detectors and their triage (`findings/TRIAGE.md`; three accepted
  and resolved, five noise, four deferred), tests for `scripts/check_links.py`
  and `scripts/targets.py` that resolve them, `.github/agents/doc-auditor.md`,
  `CODEOWNERS`, a pull request template and `RETROSPECTIVE.md`. `self-check` runs
  the detectors and fails on a finding `findings/` does not record; `doc-audit`
  also runs in the merge queue, one run per pull request (#15).
- Manifest `2027-q1` is released now that `doc-v0.3.0` exists (#15); it was
  added as a draft with the generator (#14).
- Manifest `2026-q4` is released now that `graph-v0.1.0` exists (#10); it was
  added as a draft with the graph (#8).
- Manifest `2026-q1` is released now that `contracts-v0.1.0` exists (#8).

## 0.1.0

- The framework rebuild brief, saved as `START_HERE.md`, with `CHARTER.md`,
  `ROADMAP.md`, `BACKLOG.md` and `out-of-scope/platform-infra.md`; the sync
  documentation moves from `README.md` to `SYNC.md` (#5).
- `@devloop/contracts` 0.1.0: the five v1 schemas, the six loop shapes,
  `COMPATIBILITY.md`, `VERSIONING.md`, the validators and CLI (`validate`,
  `check-compat`, `assert-disposition`, `check-repo`), checks for the fourteen
  non-negotiable rules, and the `ci` and `self-check` workflows (#5).
- `manifest/`: the first release, `2026-q1` (contracts v0.1.0, a draft until the
  tag exists), the release format and the upgrade story; `check-manifest` and the
  `manifest-compat` workflow for pull requests that touch more than one top-level
  directory (#6).
- The `release` workflow: on each push to `main` it tags every component version
  that has no tag yet, after re-running the tests, rule checks, manifest check and
  (for contracts) the compatibility check (#6).
