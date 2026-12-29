# Decision records

Choices the maintainer has made for every tool repository, so they are not
reopened by accident. Each says what was decided, why, and what follows. To change
one, add a new record that supersedes it; never edit history.

Decisions about one repository's subject (geometry, materials, solvers) stay in
that repository's `docs/decisions/`. Several records here started there; the
"Origin" line names where.

| No. | Decision | Date |
|-----|----------|------|
| [G-0001](G-0001-one-private-source-synced-copies.md) | One private source of the standard, synced into each repository (superseded by G-0012) | 2026-11-24 |
| [G-0002](G-0002-conventional-commits.md) | Commits follow Conventional Commits; PRs are squash-merged on their title | 2026-11-21 |
| [G-0003](G-0003-tags-are-permanent-releases.md) | Tags name releases only and are permanent | 2026-11-21 |
| [G-0004](G-0004-release-on-merge.md) | Merging the release pull request makes the tag and release | 2026-11-22 |
| [G-0005](G-0005-pre-1-0-and-version-lines.md) | Pre-1.0 until the maintainer decides; a repository may fix its version line | 2026-11-11 |
| [G-0006](G-0006-no-private-data.md) | No private data or private names in public repositories | 2026-11-05 |
| [G-0007](G-0007-one-docs-home-udrv.md) | One docs home per repository, the Pages site, as U/R/V/D manuals; no wiki | 2026-11-22 |
| [G-0008](G-0008-example-figures-committed.md) | Example figures are committed and embedded in their READMEs | 2026-11-05 |
| [G-0009](G-0009-deprecate-before-removing.md) | Public names are deprecated for a release before removal | 2026-11-21 |
| [G-0010](G-0010-suite-layering.md) | The repositories are layered; imports point down only (superseded by G-0022) | 2026-11-05 |
| [G-0011](G-0011-agents-md-entry-point.md) | `AGENTS.md` is the one entry point for agents and people | 2026-11-21 |
| [G-0012](G-0012-link-the-standard-call-shared-workflows.md) | Tool repositories link the standard and call shared workflows (supersedes G-0001) | 2026-12-03 |
| [G-0013](G-0013-pin-shared-workflows.md) | Tool repositories pin the shared workflows to a commit | 2026-12-03 |
| [G-0014](G-0014-shared-test-workflow.md) | One shared test workflow, with a pull request fast lane | 2026-12-03 |
| [G-0015](G-0015-owner-is-the-only-author.md) | The owner is the only author | 2026-12-03 |
| [G-0016](G-0016-four-repository-types.md) | Every repository is one of four types: guideline, tool, database, orchestrator | 2026-12-03 |
| [G-0017](G-0017-boundaries-between-repository-types.md) | Dependencies between repository types point one way, through fixed contracts | 2026-12-03 |
| [G-0018](G-0018-standard-chooses-convention-measures.md) | The standard chooses; a convention measures, and owns the rules its detectors check | 2026-12-03 |
| [G-0019](G-0019-generator-is-the-delivery-path.md) | The generator becomes the one way files reach a repository; the sync retires | 2026-12-03 |
| [G-0020](G-0020-pins-in-files-variables-are-switches.md) | Pins and lists live in committed files; variables are switches | 2026-12-04 |
| [G-0021](G-0021-labels-from-one-source.md) | Labels come from one source (shared file, `repos.yml`) and a check asks for a type label | 2026-12-04 |
| [G-0022](G-0022-layer-order-lives-in-repos-yml.md) | The layer order lives in `repos.yml`; plybook, bem and rotor-dynamics join the suite (supersedes G-0010) | 2026-12-04 |
| [G-0023](G-0023-strip-tooling-attribution.md) | The shared PR check deletes the lines agent tooling adds to a pull request body | 2026-12-04 |
| [G-0024](G-0024-local-and-global-verification-and-validation.md) | Verification and validation is local in tools and global in orchestrators; one adapter, owned by the tool, per external program | 2026-12-04 |
| [G-0025](G-0025-private-repository-values-file.md) | A private repository keeps its values in its own file and renders its thin files from it | 2026-12-05 |
| [G-0026](G-0026-public-reference-designs-can-be-local.md) | A single-tool check on a public reference design, read from a database checkout, is local (amends G-0024) | 2026-12-05 |
| [G-0027](G-0027-local-tests-result-fallback.md) | A local test run can meet `tests / result` when Actions cannot | 2026-12-05 |
| [G-0028](G-0028-worked-examples.md) | Worked examples are grouped, state their dependencies and are summarised on the site | 2026-12-09 |
| [G-0029](G-0029-gate-python-and-own-tests-workflow.md) | A repository may gate on fewer Python versions, or keep its own tests workflow (amends G-0014) | 2026-12-24 |
| [G-0030](G-0030-one-maths-thread-per-test-worker.md) | Test workers get one maths thread each, and every repository gates on Python 3.11 (amends G-0014, G-0029) | 2026-12-25 |
| [G-0031](G-0031-public-api-and-doors.md) | The API is stable at every directory level, checked by one script (extends G-0009) | 2026-12-26 |
| [G-0032](G-0032-results-from-private-data-stay-private.md) | Results computed from private data, summaries included, stay private; no private design in a tool's tests (amends G-0006, G-0017) | 2026-12-29 |
| [G-0033](G-0033-five-kinds-of-evidence.md) | Five kinds of evidence; only a comparison with measurements is validation (amends G-0007) | 2026-12-29 |
| [G-0034](G-0034-shared-rule-checks.md) | Three rules are checked in every repository, as a warning first; numbers for a published blade say where they come from | 2026-12-29 |
| [G-0035](G-0035-merge-when-checks-pass.md) | A pull request is merged when its checks pass; releases, breaking changes and moved results wait for the maintainer | 2026-12-29 |
| [G-0036](G-0036-what-never-goes-public.md) | One list of what never goes in a public repository; unpublished paper work, its code included, waits for submission | 2026-12-29 |
| [G-0037](G-0037-split-the-full-test-run.md) | The shared test workflow can split a full run over parallel jobs (amends G-0014, G-0029) | 2026-12-29 |
| [G-0038](G-0038-numbered-decisions.md) | Every decision has a number, and a yes that names it counts in any project | 2026-12-29 |
