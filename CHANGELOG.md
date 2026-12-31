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

### Added

- `reusable-tests.yml` (G-0037): with `tests.test-shards` in `repos.yml`, a full run splits
  each Python version's tests over that many parallel jobs, by whole test files
  (`shared/pytest_shard.py`), and a `coverage` job adds their coverage together. The fast
  lane is not split and `tests / result` stays the one required check. Default 1, so other
  repositories run as before; anisotropic-section-model takes 3, its full run on Python 3.12
  having reached the 90-minute limit (`ci`, `repo-profile`) (#97).
- The sync writes the line `@AGENTS.md` into each `CLAUDE.md`, so that a Claude Code
  session loads the shared rules; the rest of the file is kept (`agents`,
  `repo-profile`) (#93).
- `reusable-rules.yml` and the synced `rules.yml` (G-0034): three checks, each a warning
  until `checks` in `repos.yml` sets it to `block`. `blade-results` finds numbers for a
  published blade that do not say where they come from, in a `blade-numbers:` line;
  `bug-log-fields` finds new bug log entries that leave out a required field;
  `downstream-names` finds a name of a downstream project in `src/` or `tests/`
  (`ci`, `data-and-security`, `documentation`, `architecture`, `repo-profile`) (#93).
- `repos.yml`: 1d-fem takes up the public API check (G-0031), with two public doors, and its
  drawing modules, which need the plot extra, are left out of the core install check (#89).
- `repos.yml`: anisotropic-section-model takes up the public API check (G-0031), with eight
  public doors (#87).
- `shared/public_api.py`: a parameter whose type hint alone changes no longer needs a
  label; the check lists each one for the reviewer (`api-stability`, G-0031) (#85).
- `repos.yml`: laminate-constitutive-model, plybook and shell-fem take up the public API
  check (G-0031) (#83).
- `shared/public_api.py` records a parameter's default path without the folder it is in,
  so that a record made on one machine holds on another (#83).
- `repos.yml`: bem and rotor-dynamics take up the public API check (G-0031), each with
  its package as its one public door (#82).
- `shared/public_api.py`: a deprecated name may move from a door's `__all__` to its
  `__deprecated__`, where the check still holds it until it is removed
  (`api-stability`) (#82).
- The API is stable at every directory level (G-0031): `shared/public_api.py`,
  `reusable-api.yml` and the synced `api.yml` compare the names of a tool's public
  doors, and of every directory's own `__all__`, with their record and with `main`. A
  removed or changed name needs the `breaking` label, or the new `internal-breaking`
  label where only an inner directory offers it. The check also finds imports that go
  past a directory's or another tool's door. On only for a repository with an `api`
  value in `repos.yml`; none has one yet, so other repositories get only the new
  label. A module may hold up to 1,000 lines, 400 staying the aim (`api-stability`,
  `architecture`, `ci`, `labels`, `repo-profile`) (#80).

### Fixed

- `shared/public_api.py`: the check saw only the type of a constant that is an array, an
  object or a mapping of functions, and nothing of a module that a door lists, so a
  flipped sign or a removed function passed. It now records what such a constant holds,
  and takes a listed module's names as names of the door that lists it. A repository
  whose record gains from this rewrites it with `--update` when its pin moves, and needs
  no label for it (`api-stability`) (#106).

### Changed

- `data-and-security`: `PRIVATE_WORDS` is saved as a Dependabot secret too, and a pull request
  from a fork, which passes unscanned, has its text read before it is merged. This
  repository's own `checks.yml` now fails, as the shared workflow does, when the list is
  empty on a pull request that is not from a fork (#104).
- `planning` (G-0038): every decision for the maintainer has a number, its pull request or
  issue, and a yes that names the number counts in whichever project it was given. The
  request is not edited once asked and names its commit. The project that owns the work
  records the outcome, then removes `needs-decision`, which only the maintainer did
  before. Shared agent rule 8 and the decision request form say so (`agents`, `labels`,
  `pull-requests`) (#102).
- `reusable-tests.yml` measures coverage with the `sysmon` core on Python 3.12 and later,
  which added 4 % to four long tests where the older one added 30 %, with the same total
  (#100).
- The synced `tests.yml` gives nightly and manual runs a concurrency group of their own, so
  a push to `main` no longer cancels a nightly run that waits (`ci`) (#100).
- `data-and-security` (G-0036) opens with one list of what never goes in a public
  repository, in files or anywhere else public. New in it: unpublished paper work, its
  code included, stays in a private repository until the paper is submitted. Shared
  agent rule 4 links to the list (`agents`, `documentation`) (#95).
- `data-and-security` (G-0032): results computed from private or commercially sensitive
  data, summaries and published designs included, never go in a public repository;
  they go in a private one kept for results. Shared agent rule 4 says so too
  (`agents`, `repo-types`, `testing`) (#91).
- `verification_and_validation` (G-0033): five kinds of evidence (equations, numerics,
  code to code, published study, measurement), and only a comparison with
  measurements is called validation. The local and global split is unchanged
  (`documentation`) (#91).
- `documentation`: a bug log entry goes in with the fix or within a week of its issue,
  whichever is sooner. New entries also record affected versions and effect on results
  and, after a wrong result, why the tests missed it, whether similar code has the
  fault, and the check that now catches it (`agents` rule 14, `principles`) (#91).
- `pull-requests` (G-0035): a pull request is merged once its checks pass, with no
  separate review; a release, a breaking change, a default or stored result that moves
  beyond round-off, and a change to the standard wait for the maintainer's yes.
  `testing` defines round-off (`agents`, `workflow`, `releasing`, `api-stability`,
  `labels`, `principles`) (#91).
- `data-and-security` (G-0032): a private design never enters a tool's tests or examples,
  not even a skipped one; a published design may be read from a local checkout, and its
  published values and their tolerances may be in public tests. `testing`,
  `repo-types`, `documentation` and `verification_and_validation` link to it instead of
  repeating it (#91).
- `architecture`: a downstream project is a tool in a higher layer or an orchestrator, not
  a tool in the same layer or a lower one (#91).
- `agents` says which Claude model to use for which work, and `planning` has a one-page
  weekly report template (#91).
- `reusable-tests.yml` (G-0030): the pytest job gives each worker one maths thread and hands tests out with `--dist worksteal` (`tests.dist` in `repos.yml` changes it), measures coverage on full runs only, and passes `-m ""` on a full run, so a repository whose `addopts` leave out the slow tests runs them there. Every repository gates on Python 3.11, and 1d-fem's examples run in 4 shards. anisotropic-section-model's whole suite goes from 58 to 79 minutes to 19 (`ci`, `testing`, `repo-profile`) (#78).
- `tests.gate-python` and `tests.own-workflow` in `repos.yml` (G-0029): a repository can choose the Python versions a pull request and a push to `main` test, the others running nightly, and can keep its own `tests.yml`, which the sync then leaves alone. shell-fem gates on 3.11 and runs its examples in 6 shards; implicit-geometry-kernel keeps its own workflow, which splits its suite over machines; other repositories run as before (`ci`, `repo-profile`) (#76).
- `reusable-tests.yml`: the pytest job's limit rises from 45 minutes to 60 in the fast lane and 90 in the full lane, as the examples job already does. anisotropic-section-model's suite reached the 45-minute limit on both lanes (a pull request cancelled at 98% with no failing test, and main after a merge), so its merges were blocked; other repositories run as before (`testing`, `ci`) (#74).
- `reusable-tests.yml`: the examples job can run as `tests.examples-shards` parallel jobs, each with `EXAMPLES_SHARD` and `EXAMPLES_SHARDS` set so `run_all.py` runs only its share; default 1, so other repositories run as before. anisotropic-section-model takes 4, its examples having reached 17 to 26 minutes against the 30-minute limit (`testing`, `ci`, `repo-profile`) (#72).
- `repos.yml`: 1d-fem's `tests.setup` installs its own `requirements/sections.txt` and `requirements/geometry.txt` before onedfem, which now declares its siblings by range as the ci standard's sibling-pin rule asks (samhughes-fea/1d-fem#226) (#70).
- `documentation` (G-0028): worked examples live in `examples/<group>/NN_name/` beside `src/`, open their README with a Repositories used table checked against their imports, build a public reference design through the database, the geometry tool and the ply book tool, and get a summary page on the site and a row in their V document; a database may hold worked examples that build its designs through the tools, pinned by tag (`repo-types`) (#68).
- `verification_and_validation` (G-0026): one tool against a published number of
  a public reference design stays local, reading the design from a reference-
  design database checkout (skipped without one, never copied or fetched
  elsewhere; the numbers it computes from them are never committed); private
  data, several tools or a whole-design study stays global (#54).
- `repos.yml`: plybook's `tests.setup` installs its own `requirements/suite.txt`, which pins laminate-constitutive-model and the geometry kernel by tag, as the ci standard's sibling-pin rule asks; its layer comment names the kernel it imports (#65).
- `conventional / bug-log` and the audit also take a bug log split into a
  folder of area pages, `docs/**/*bug_log*/<area>.md` (#62).
- Opening an issue first is enforced: shared agent rule 15, a pull request
  checklist line, the new `conventional / issue` check (the body links an
  existing issue with `Closes`, `Refs`, `Fixes`, `Resolves` or `Part of`;
  Dependabot's and the sync's pull requests are exempt; a release pull request
  refs its release plan issue), and the settings audit lists pull requests
  merged without one. The trivial-change exemption is gone (#60).
- `tests`: the `examples` job sets `EXAMPLES_LANE` to `fast` on a pull request
  and `full` otherwise; `run_all.py` may leave out slow examples in the fast lane
  ([testing](standards/testing.md#examples)). A full run's examples get 90
  minutes (#53).
- `ci`: the local `tests / result` fallback builds its environment as CI does,
  installs the `system-packages` equivalent off Linux, and sets `PYTHONUTF8=1`
  on Windows (#58).
- Bug logging is enforced: shared agent rule 14 logs a bug in the D manual
  when it is found, the pull request checklist asks for its Fixed entry, the
  new `conventional / bug-log` check fails a `bug` pull request that changes no
  `docs/**/*bug_log*.md` page (`bug-log` input; empty turns it off), and the
  settings audit reports a repository with no bug log page (#56).
- `ci`: when Actions cannot run a pull request's tests, the maintainer may run
  the whole suite locally on its head commit with `scripts/local_result.py`,
  which posts `tests / result` = success if it passes; required checks accept
  any source (G-0027, `github-settings`, #57).
- A repository not in `repos.yml` (a private one) keeps its values in its own
  `.github/standard.yml` and renders its files with `render.py --values`, in
  place of writing them by hand; with `private: true` it gets no `codeql.yml`
  or `private-words.yml`. The shared `release.yml` takes a `version-file` for a
  package laid out as `src/` itself (G-0025, `repo-profile`, #51).
- `tests`: the shared test workflow takes a `coverage-floor` (repos.yml
  `tests.coverage-floor`, default none), held on full runs only, since the fast
  lane runs part of the suite; the geometry kernel keeps its 78 % floor.
  shell-fem and anisotropic-section-model install their sibling packages from
  their own `requirements/` files, so each pin has one home (#49).
- `ci`: `conventional / authorship` is a required check; a repository not yet on
  the shared `tests.yml` requires its own test jobs. `github-settings`: the
  `main` ruleset needs 0 approvals while there is one maintainer and allows
  squash only, the bypass is for pull requests only, the squash message must
  not be the branch commits, and this repository's tag ruleset covers its
  component tags (#44).

### Added

- G-0020: every tool repository pins the sibling packages it installs once, in
  its own `requirements/*.txt`, which its workflows, `repos.yml` and other
  repositories' checks install. Lists a check needs (the kernel's consumers) are
  committed files too, so no repository variable or secret carries pins or
  package lists; a variable is only a switch, and a secret goes once nothing
  reads it (`ci.md`, `github-settings.md`). The audit fails a variable or secret
  no workflow reads, a variable holding a pin or a list, and a sibling pin below
  the floor its consumer's `pyproject.toml` declares. Its token needs Variables
  and Secrets read (`SYNC.md`) (#33).
- `documentation`: the standard set of README badges, their order, sources and
  when each applies; no vanity badges and no private sources. This repository's
  README shows its own (#36).
- `new-repository.md`: the set-up checklist for a new repository, in order and
  by type (settings, automation permissions and tokens, rulesets, security,
  sync, documentation domain, first release), linking the page that holds each
  rule; `README.md` points to it from "Where to start" (#32).
- `verification_and_validation` (G-0024): local V&V lives in the tool against
  closed forms, published benchmarks and proven codes on the same model; global
  V&V lives in the orchestrator against published studies of reference designs
  and whole-system codes. The tool whose local checks use an external program
  owns its adapter; an orchestrator imports it. Rules for recorded reference
  numbers, licensed programs and no repository of external programs.
  `repo-types` lets a tool hold such adapters and adds the tool -> external
  program contract (#48).
- Tests: the pull request strip removes the attribution header for any login,
  project and thread link, and several requesters (#52).
- Strip the lines agent tooling adds to a pull request body (G-0023): the
  shared `pr-title` workflow's new `strip-attribution` job deletes the
  attribution comment, the "Requested by" line, the "Generated by Claude Code"
  footer and the session link when a pull request is opened or edited, and the
  `authorship` job now reads the cleaned body. Callers grant
  `pull-requests: write` (#47).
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
- `documentation`: package metadata names the MIT licence: `license = "MIT"` and
  `license-files` in `pyproject.toml`, `"license": "MIT"` in `package.json`; this
  repository's packages switch from `UNLICENSED` to MIT (#38).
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

- `release`: the build and release-notes jobs no longer run `git fetch origin
  main` after a checkout with `persist-credentials: false`; on a private
  repository that fetch had no credentials, so the run failed before tagging.
  The checkout's `fetch-depth: 0` already holds `origin/main` (#55).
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
