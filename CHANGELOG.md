# Changelog

Every change to the standard, newest first. Each line ends with its pull request.
The version is in synced file headers, so a tool repository shows which version
of the standard it follows.

## Unreleased

### Added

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
- `private: true` in `repos.yml` for a tool repository that holds sensitive data:
  `sync` shows only whether it changed, and `audit` leaves it out of the public
  report and issue; `reference-blades` is marked private (#PR).

### Changed

- The repository is public: `AGENTS.md` rule 1 and `SYNC.md` now say every file
  is public text, and the `private/` folder is dropped (#6).

### Fixed

- `sync` skips a repository its token cannot reach (not created yet, or not
  granted to `SYNC_TOKEN`) with a warning, instead of failing the run (#7).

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
