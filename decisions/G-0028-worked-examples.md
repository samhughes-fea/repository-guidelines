# G-0028. Worked examples are grouped, state their dependencies and are summarised on the site

**Decision.** Every tool repository keeps its worked examples in `examples/`
beside `src/`, in one subdirectory per group, each example numbered uniquely in
the repository. Each example's README opens with a Repositories used table that
names every other repository it needs, with its role (input, reference or data)
and version, under the repository that owns the name; a test checks the table
against the code's imports. An example on a public reference design reads it from
the reference-design database by catalogue key and builds it through the
geometry and ply book tools. The docs site has a summary page for every example,
grouped as the folders are, and each example that checks against a reference
adds a row to its V document. A database may have worked examples too, which
build its designs through the tools pinned by tag; this amends the database type
of [G-0016](G-0016-four-repository-types.md), whose data is still read with no
code.

**Why.** The maintainer asked for it (2026-12-09) after a review of the tool
repositories' examples found five layouts, no stated dependencies though about a
third of the examples import another suite repository, examples that build a
reference design's geometry and laminates themselves from derived files, and
summaries on the site that ranged from one page per example to none. Examples
written by several tools started to blur which tool does what; a stated
dependency, one layout and one place on the site make the boundary visible. The
maintainer added (2026-12-09) that the reference-design database should show its
windIO files building each blade, in full or as hot-spot sections, through the
geometry and ply book tools.

**Follows.** [documentation](../standards/documentation.md#worked-examples) owns
the rule. Cross-tool comparisons stay global, in the orchestrator
([G-0024](G-0024-local-and-global-verification-and-validation.md)); results
computed from a reference design are not committed
([G-0026](G-0026-public-reference-designs-can-be-local.md)).
