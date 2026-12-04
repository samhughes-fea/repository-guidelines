# Changelog

Every change to the standard (`standards/`, `decisions/`, `sync/`, `shared/`,
the shared `reusable-*.yml` workflows and the sync scripts), newest first. Each
line ends with its pull request. The version is in synced file headers, so a tool
repository shows which version of the standard it follows.

A release dates the `Unreleased` heading in a pull request titled
`chore(release): prepare standard X.Y.Z`; on merge, `release.yml` tags
`standard-vX.Y.Z` on that commit. The framework's packages keep their own
changelogs: [framework](framework/CHANGELOG.md),
[graph](machinery/graph/CHANGELOG.md),
[documentation](conventions/documentation/CHANGELOG.md) and
[generator](generator/CHANGELOG.md).

## Unreleased

### Changed

- `ci`: `conventional / authorship` is a required check; a repository not yet on
  the shared `tests.yml` requires its own test jobs. `github-settings`: the
  `main` ruleset needs 0 approvals while there is one maintainer and allows
  squash only, the bypass is for pull requests only, the squash message must
  not be the branch commits, and this repository's tag ruleset covers its
  component tags (#44).

### Added

- `data-and-security`: the private-words check. Every public repository runs the
  synced `private-words.yml`, which calls `reusable-private-words.yml` and scans
  tracked files and pull request text for the words in its `PRIVATE_WORDS` secret
  (`shared/private_words.py`, also this repository's own scan); `private-words /
  scan` is a required check on `main` (#46).
- `repos.yml`: plybook (layer 3), bem (layer 1) and rotor-dynamics (layer 7)
  join the suite as tools; shell-fem, anisotropic-section-model and 1d-fem move
  up one layer to make room for plybook. G-0022 makes `repos.yml` the one home of
  the layer order and supersedes G-0010 (#45).
- `documentation`: every repository carries an MIT `LICENSE` in the maintainer's
  name; this repository now has one (#37).
- Labels from one source (G-0021), following the geometry kernel's use of
  them: area labels are made from each repository's `scopes` in `repos.yml`, which
  now give each scope its description, plus its own `labels` there if any; the
  repository's `.github/labels.yml` is retired. `area: docs-site`,
  `area: examples` and the `consumer-gap` flag join the shared labels; the gap
  form sets `consumer-gap`. `label-sync` also runs weekly to delete labels made
  by hand. The shared PR check has a `labels` job asking for exactly one type
  label, and `pr-title` re-runs when labels change. This repository adopts the
  same labels (#42).
- `documentation`: a Navigation section: start-here reading paths on the landing
  page, chooser pages for alternatives, two-way links between R, V and the API,
  an example gallery, abbreviations in R0, coloured kind labels in the API
  reference (`mod`, `class`, `abc`, `dataclass`, `enum`, `exc`, `alias`, `meth`,
  `cmeth`, `smeth`, `func`, `prop`, `attr`, `data`, `const`, `deprecated`), and pages
  ordered by key (#35).
- G-0018: where a convention exists, it owns the rules its detectors check and
  the standard holds only the choices on top. `documentation.md` maps the U/R/V/D
  manuals onto the convention's page types, and `architecture.md`'s depth limit
  is a policy value for the layout detector, so the two no longer disagree (#25).
- G-0019: the generator becomes the one way files reach a repository; the steps
  for retiring the sync are in `ROADMAP.md` (#25).
- `repo-types`: the four repository types (guideline, tool, database,
  orchestrator), what each may hold and depend on, the direction of dependencies
  and the contract at each boundary; profiles map to types. Decisions G-0016 and
  G-0017 (#19).
- One shared test workflow for every python-package repository: the synced
  `tests.yml` and `reusable-tests.yml` (lint and type check, tests, build and core
  install, examples, with the same commands everywhere), the repository
  conventions they rely on, a pull request fast lane (tests not marked `slow`, in
  parallel, oldest and newest Python; everything on `main`, nightly and with the
  new `full-ci` label), `tests` values in `repos.yml`; decision G-0014 (#16).

### Changed

- `github-settings`: the documentation audit's token is the `DOC_AUDIT_TOKEN`
  repository secret; "Allow GitHub Actions to create and approve pull requests"
  stays off (#41).
- `repos.yml`: shell-fem, anisotropic-section-model and 1d-fem have docs sites
  (`docs-site: true`): each deploys its Sphinx U/R/V/D site to Pages from
  `docs.yml`, so the sync links their issue choosers to the site and the audit
  checks Pages (#41).
- `repos.yml`: laminate-constitutive-model has a docs site (`docs-site: true`), so
  the sync links its issue chooser to the Pages site and the audit checks Pages
  (laminate-constitutive-model#18) (#31).
- `README.md` says where to start for each kind of reader and what each folder
  holds, and that `START_HERE.md` is the original brief; `AGENTS.md` lists every
  check CI runs, with `git fetch --tags` first, and points to the scopes the
  title check accepts instead of a list that disagreed with it (#28).
- The standards read the same in any repository: examples and lists no longer
  name one suite's subject (blades, aerofoils, CalculiX, wind energy), the scope
  lines say which repository types each page binds, and `repo-types.md` says
  tools and orchestrators are Python packages (#27).
- The shared rules in every repository's `AGENTS.md` block and the shared pull
  request checklist are rendered from `standards/agents.md` and
  `standards/pull-requests.md`, so each has one home; the two lists, which had
  drifted (12 rules against 10), are merged into one of 13. The plan doc is named
  in a line of its own (`@@plan_doc_line@@`) (#26).
- Each tool's place in the suite is its `layer` in `repos.yml`, checked against
  the siblings it installs in CI, instead of a chart in `architecture.md` and a
  table in `SYNC.md` that repeated the list (#26).
- The owner is the only author of commits and pull requests (G-0015): the
  co-author footer and the session link in pull request bodies are gone, the
  synced `AGENTS.md` block gains rule 13, and the shared `pr-title` workflow
  gains an `authorship` job (#17).
- The synced standards (`data-and-security.md`, `testing.md`) no longer name the
  private reference repository; the render test now guards them with the
  `PRIVATE_WORDS` secret (#10).
- The repository is public, so: the render test reads the confidential words
  it guards against from the `PRIVATE_WORDS` secret instead of the code; the
  private blades repository leaves `repos.yml` (a sensitive repository is not
  synced from here); and the sync never writes a private target's diff to the
  run summary (#8).
- The repository is public: `AGENTS.md` rule 1 and `SYNC.md` now say every file
  is public text, and the `private/` folder is dropped (#6).

### Fixed

- The authorship check reads the pull request body when it runs, not from the
  event, so re-running it after an attribution line is deleted passes (#46).
- Private data has generic names: `PRIVATE_DATA_DIR`, a `private_data/` folder
  and the `private_data` test marker, with a one-release fallback for the older
  names; `data-and-security.md` says public names are never taken from a private
  data set or its repository, and G-0006 is reworded to match (#23).
- The confidential-words scan covers every tracked file and file name, plus each
  pull request's title, body and commit messages, instead of `sync/` and
  `standards/` only; a hit is reported by place, never by word, and a push to
  `main` fails when the `PRIVATE_WORDS` secret is empty (#23).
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
