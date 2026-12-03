# Changelog

Every change to the standard, newest first. Each line ends with its pull request.
The version is in synced file headers, so a tool repository shows which version
of the standard it follows.

## Unreleased

### Added

- `repo-types`: the four repository types (guideline, tool, database,
  orchestrator), what each may hold and depend on, the direction of dependencies
  and the contract at each boundary; profiles map to types. Decisions G-0016 and
  G-0017 (#19).
- The framework rebuild brief, saved as `START_HERE.md`, with `CHARTER.md`,
  `ROADMAP.md`, `BACKLOG.md` and `out-of-scope/platform-infra.md`; the sync
  documentation moves from `README.md` to `SYNC.md` (#5).
- `framework/` (`@devloop/contracts` 0.1.0): the five v1 schemas, the six loop
  shapes, `COMPATIBILITY.md`, `VERSIONING.md`, the validators and CLI
  (`validate`, `check-compat`, `assert-disposition`, `check-repo`), checks for the
  fourteen non-negotiable rules, and the `ci` and `self-check` workflows (#5).
- `manifest/`: the first release, `2026-q1` (contracts v0.1.0, a draft until the
  tag exists), the release format and the upgrade story; `check-manifest` and the
  `manifest-compat` workflow for pull requests that touch more than one top-level
  directory (#6).
- The `release` workflow: on each push to `main` it tags every component version
  that has no tag yet, after re-running the tests, rule checks, manifest check and
  (for contracts) the compatibility check (#6).
- `machinery/graph/` (`@devloop/graph` 0.1.0): Python extractors (symbols,
  typed dependency edges, directories, git history, doc index), `graphify` with
  depth, token budgets and `summary_source`, the deterministic queries, the
  `graphify` composite action, and its tests. The worked example's Python module
  (`conventions/documentation/worked-example/src/`) it is tested against. A root
  `package.json` makes the packages npm workspaces. Draft manifest `2026-q4` adds
  the graph (#8).
- `conventions/` (`doc-v0.1.0`): `INDEX.md` and the documentation convention
  (spec, rationale, taxonomy, naming, layout, changelog), and the worked example's
  findings, fixes, recorded bundles, triage log and retrospective. CI re-records the
  bundles and checks success criteria 5 and 6 against them. The doc domain takes
  its version from the convention's changelog until it has a package (#10).
- `machinery/documentation/` (`@devloop/documentation` 0.2.0, `doc-v0.2.0`) and
  `machinery/INDEX.md`: the coverage, xref, naming and layout detectors, the
  doc-auditor and name-proposer judges with their tool surfaces and harness,
  `emit-finding` (library, CLI and composite action) and `registry.json`. The
  documentation convention moves to 0.2.0: two new classes, every finding carries
  `context_acquired`, and the bucket rule is explicit (#13).
- `generator/` (`@devloop/generator` 0.1.0: `init`, `sync-manifest`, `validate`,
  `check-compat`; dry run by default, generated regions, commits on a new branch,
  never pushes), `adopters/copier` and `adopters/templates` (policy, `doc-audit`
  stub, auditor adapter, findings store), the reusable `doc-audit` workflow,
  `examples/worked-example-index.md`, and draft manifest `2027-q1`
  (doc v0.3.0). `@devloop/documentation` 0.3.0: `detect --store` skips findings
  the store already holds (#14).
- One shared test workflow for every python-package repository: the synced
  `tests.yml` and `reusable-tests.yml` (lint and type check, tests, build and core
  install, examples, with the same commands everywhere), the repository
  conventions they rely on, a pull request fast lane (tests not marked `slow`, in
  parallel, oldest and newest Python; everything on `main`, nightly and with the
  new `full-ci` label), `tests` values in `repos.yml`; decision G-0014 (#16).

- Dogfood (Phase 7): this repository's own `.docs-policy.yml` (manifest
  `2027-q1`), its findings store `findings/` with twelve findings from the
  documentation detectors and their triage (`findings/TRIAGE.md`; three accepted
  and resolved, five noise, four deferred), tests for `scripts/check_links.py`
  and `scripts/targets.py` that resolve them, `.github/agents/doc-auditor.md`,
  `CODEOWNERS`, a pull request template and `RETROSPECTIVE.md`. `self-check` runs
  the detectors and fails on a finding `findings/` does not record; `doc-audit`
  also runs in the merge queue, one run per pull request. `@devloop/documentation`
  0.4.0: `detect` reads the policy's scope, and the store key includes the rule
  that fired (#15).

### Changed

- `repos.yml`: laminate-constitutive-model has a docs site (`docs-site: true`), so
  the sync links its issue chooser to the Pages site and the audit checks Pages
  (laminate-constitutive-model#18) (#31).
- The owner is the only author of commits and pull requests (G-0015): the
  co-author footer and the session link in pull request bodies are gone, the
  synced `AGENTS.md` block gains rule 13, and the shared `pr-title` workflow
  gains an `authorship` job (#17).
- Manifest `2027-q1` is released now that `doc-v0.3.0` exists (#15).
- Manifest `2026-q4` is released now that `graph-v0.1.0` exists (#10).
- The synced standards (`data-and-security.md`, `testing.md`) no longer name the
  private reference repository; the render test now guards them with the
  `PRIVATE_WORDS` secret (#10).
- Manifest `2026-q1` is released now that `contracts-v0.1.0` exists (#8).
- The repository is public, so: the render test reads the confidential words
  it guards against from the `PRIVATE_WORDS` secret instead of the code; the
  private blades repository leaves `repos.yml` (a sensitive repository is not
  synced from here); and the sync never writes a private target's diff to the
  run summary (#8).

- The repository is public: `AGENTS.md` rule 1 and `SYNC.md` now say every file
  is public text, and the `private/` folder is dropped (#6).

### Fixed

- Private data has generic names: `PRIVATE_DATA_DIR`, a `private_data/` folder
  and the `private_data` test marker, with a one-release fallback for the older
  names; `data-and-security.md` says public names are never taken from a private
  data set or its repository, and G-0006 is reworded to match (#23).
- The confidential-words scan covers every tracked file and file name, plus each
  pull request's title, body and commit messages, instead of `sync/` and
  `standards/` only; a hit is reported by place, never by word, and a push to
  `main` fails when the `PRIVATE_WORDS` secret is empty (#23).
- `doc-audit` (`@devloop/documentation` 0.5.0) keeps one findings branch and
  pull request at a time instead of opening a new one on every push, opens it
  with a `token` secret because `github-settings.md` keeps Actions from opening
  pull requests, and files findings from the default branch only (#21).
- The synced `label-sync.yml` also runs when the sync moves its pinned
  `guidelines-ref`, so a change to the shared labels reaches each repository;
  before, it ran only when the repository's own `labels.yml` changed (#20).
- The shared CodeQL workflow pins `github/codeql-action` v4 by commit SHA, as
  `ci.md` asks, instead of the `v3` major tag (#20).
- `ci.md`'s concurrency example no longer cancels runs on `main` (#20).
- This repository follows its own Dependabot rule: monthly grouped updates for
  Actions, npm and pip (#20).
- `sync` skips a repository its token cannot reach (not created yet, or not
  granted to `SYNC_TOKEN`) with a warning, instead of failing the run (#7).
- This changelog and decision record G-0006 no longer name the private blades
  repository (#18).

## 0.2.1 - 2026-12-03

### Changed

- The synced callers pin the shared workflows, and the label sync its base
  labels, to the last commit that changed a shared workflow or `shared/`, not to
  `main`; decision record G-0013 (#12).
- `data-and-security` and `testing` no longer name the private data repository;
  the private-words check flagged both (#12).

## 0.2.0 - 2026-12-03

The tool repositories link the standard and call shared workflows instead of
carrying copies ([G-0012](decisions/G-0012-link-the-standard-call-shared-workflows.md)).

### Added

- Shared workflows `reusable-pr-title.yml`, `reusable-label-sync.yml`,
  `reusable-codeql.yml` and `reusable-release.yml` in `.github/workflows/`;
  this repository's own `pr-title` calls the shared one (#11).
- Decision record G-0012, superseding G-0001 (#11).

### Changed

- The synced `pr-title`, `label-sync`, `codeql` and `release` workflows are thin
  callers with the repository's values from `repos.yml` as inputs (#11).
- The `AGENTS.md` block and the release checklist link the standards by URL (#11).
- The base labels move to `shared/labels.base.yml`, read by the shared
  `label-sync` at run time (#11).
- `repos.yml` holds each repository's values; the kernel's scopes now match its
  own labels (#11).
- `audit` reads the standard's version from the synced `pr-title.yml` header (#11).

### Removed

- The render no longer copies `standards/` into `docs/conventions/standard/` or
  seeds `.github/repo.yml`, and deletes both and `.github/labels.base.yml` where
  an earlier version wrote them (#11).
- `release.yml` no longer uploads to PyPI: trusted publishing does not accept a
  called workflow, so a repository that publishes adds its own job (#11). No
  repository publishes today.

## 0.1.1 - 2026-11-24

### Added

- The bug form asks for the system libraries the package loads (GEOS, Gmsh,
  CalculiX) and where they came from (#4).

## 0.1.0 - 2026-11-24

### Added

- The standards, generalised from implicit-geometry-kernel's conventions:
  principles, agents, commits, pull requests, workflow, labels, releasing,
  versioning, CI, testing, documentation, API stability, typing, architecture,
  data and security, GitHub settings, planning, and the repository profile (#1).
- Decision records G-0001 to G-0011 (#1).
- `sync/`: issue forms, pull request template block, base labels, `pr-title`,
  `label-sync`, CodeQL, Dependabot and a generic `release.yml` that reads
  `.github/repo.yml`; `AGENTS.md` and `SECURITY.md` shared blocks (#2).
- `repos.yml`, `scripts/render.py`, `scripts/audit.py` and their tests; the
  `sync` (dry run unless applied), `audit` and `checks` workflows (#2).

### Changed

- Changelog headings are Keep a Changelog's `## [X.Y.Z] - YYYY-MM-DD` under a
  `## [Unreleased]` top section; the release workflow also accepts them without
  brackets. Synced standards go to `docs/conventions/standard/` (#1, #2).

### Fixed

- The sync token also needs **Workflows** and **Issues** read and write: the sync
  pushes `.github/workflows/` files and labels and assigns its pull request
  (README "Sync token", `sync.yml` header) (#3).
