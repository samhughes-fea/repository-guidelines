# Repository types

Every repository is one of four types. The type says what the repository is
for, what it may hold, and what it may depend on. The profile in `repos.yml`
([repo-profile](repo-profile.md)) says which synced files it gets; a type maps to
one profile.

| Type | Purpose | Profile | Examples |
|---|---|---|---|
| **guideline** | Holds a standard and the machinery that applies it | none (it is the source) | this repository |
| **tool** | An installable Python library that does one job well | `python-package` | the repositories in [architecture](architecture.md#across-the-suite) |
| **database** | Curated input data, with its schema | `data-repo` | a private data catalogue |
| **orchestrator** | Runs an end-to-end pipeline for one application, built on tools and data | `python-package` | a private design pipeline |

Write a repository's type at the top of its `SCOPE.md`, so a reader knows the
rules below apply.

## guideline

**For:** the standards, decision records, shared workflows, synced templates and
the sync that delivers them.

- **May hold:** prose standards, `decisions/`, `reusable-*.yml` workflows, the
  `sync/` templates, `repos.yml`, and tooling that checks or applies the standard.
- **Must not hold:** any other repository's code, data or results; a private
  name; anything one repository needs and no other does.
- **Depends on:** nothing in the suite. It knows its consumers only through the
  values in `repos.yml`.
- A guideline repository that holds private guidance (writing style, for
  example) is private and is not synced; it is linked from the repositories that
  use it.

## tool

**For:** one subject (geometry, materials, a solver), as a library others import.

Tools and orchestrators are Python packages: the `python-package` profile, and
the standards on testing, typing, versioning, releasing and API stability,
assume it. A tool in another language needs its own profile, added here first.

- **May hold:** `src/<package>/`, its tests, examples, docs and benchmarks built
  from public or synthetic inputs; optional adapters for the external programs
  its local verification and validation compares against, with their recorded
  output numbers ([external-codes](verification_and_validation/external-codes.md)).
- **Must not hold:** confidential data or anything derived from it; a study or
  campaign script; code that names or special-cases a consumer
  ([architecture](architecture.md#across-the-suite)).
- **Depends on:** tools below it, by release tag; the guideline repository's
  shared workflows and standard. Never on an orchestrator. `src/` never depends
  on a database; tests and examples may read a database checkout and skip when
  it is absent ([data-and-security](data-and-security.md#private-data)).

## database

**For:** input data that several consumers read, kept once, with its provenance.

- **May hold:** data files, a versioned schema for them, a changelog, provenance
  and data class for each entry, checks that validate files against the schema,
  and worked examples in `examples/` that build its designs through the tools
  (a design's geometry and laminates from its definition, drawn and checked;
  [documentation](documentation.md#worked-examples)).
- **Must not hold:** analysis or model code of its own; results computed by a
  tool or orchestrator, outside its examples' folders; code a consumer must import
  to read it.
- **Depends on:** nothing in the suite at run time. Its checks may use the
  guideline repository's shared workflows. Its examples install the tools they
  call by release tag from `examples/requirements.txt`; reading the data never
  needs them. Why: the database is where a reader first meets a design, and an
  example beside it shows the design as the suite builds it, while consumers
  still read the files with no code.
- Usually private; a private database is not listed in the public `repos.yml`
  and renders its thin files from its own values file
  ([repo-profile](repo-profile.md#a-repository-not-in-reposyml)).

## orchestrator

**For:** an end-to-end pipeline for one application: from a parameter file to
meshes, solver decks, loads, results and reports. It is an installable package
with a command line, so it gets the same checks as a tool.

- **May hold:** the pipeline and its command line, the input schema for its
  parameter files, drivers for external programs that no single tool's checks
  use (whole-system codes, decks that combine several tools), its global
  verification and validation
  ([global](verification_and_validation/global.md)), models
  specific to its application (site conditions, design load cases), the glue
  that maps database records onto tool inputs, and scripts that regenerate its
  figures and reports.
- **Must not hold:** a generic model or algorithm another repository could use
  (geometry, laminate theory, a general solver): that belongs in a tool, and the
  orchestrator imports it. A copy of a tool's code, of a tool's adapter for an
  external program, or of database files. When the orchestrator is public,
  results computed from private data
  ([data-and-security](data-and-security.md#private-data)). A gap found here is
  logged as an issue in the tool or database, not patched locally.
- **Depends on:** tools, by release tag; databases, by tag or commit; external
  programs, found by an environment variable and their version recorded; the
  guideline repository. Nothing depends on an orchestrator.
- Often private; then it follows the same rule as a private database for
  `repos.yml`.

## Dependency direction

```
          guideline           standard, shared workflows, templates
              ^
              |  (every repository: links, synced files, pinned workflows)
              |
  orchestrator --> tool --> tool below      code: by release tag
        |            :
        |            : tests and examples only, optional
        v            v
          database                          data: by tag or commit
```

- Arrows point from the repository that depends to the one depended on. No
  arrow points into an orchestrator, and no arrow leaves a database or the
  guideline repository.
- Cycles are not allowed between types or within the tool layers
  ([G-0022](../decisions/G-0022-layer-order-lives-in-repos-yml.md)).

## Contracts at each boundary

What crosses a boundary is fixed and versioned; nothing else does.

| Boundary | What crosses | Pinned by | Who changes it |
|---|---|---|---|
| guideline -> any | links to the standard by full URL; synced thin files with the standard's version in a header; the shared `AGENTS.md` block | the sync's pull request in the consumer | the guideline repository; the consumer merges the sync PR |
| guideline -> any | `reusable-*.yml` workflows, called with the consumer's `repos.yml` values as inputs | full commit SHA ([G-0013](../decisions/G-0013-pin-shared-workflows.md)) | the guideline repository, reviewed as a change to every consumer |
| tool -> tool below | the lower tool's public API ([api-stability](api-stability.md)) | release tag ([releasing](releasing.md#pinning)) | the lower tool, deprecating before removing |
| orchestrator -> tool | the tool's public API only; no private names (`_x`), no monkey-patching. Back the other way: bug reports ([below](#bugs-flow-back-to-the-tool)) | release tag | the tool; the orchestrator moves its pin |
| tool -> external program | input and output files in the program's own format, through the tool's optional adapter; used by its local checks only ([external-codes](verification_and_validation/external-codes.md)) | the program's version, recorded with every result and recorded reference file | the tool |
| orchestrator -> external program | the tool's adapter, imported, or the orchestrator's own for a program no single tool needs | the program's version, recorded with every result | the owner of the adapter |
| orchestrator or tool tests -> database | data files in the database's documented format, validated by its schema | the database's tag or commit, recorded with every result | the database, bumping the schema version on a breaking change |

Rules that follow:

- **The database owns its format; the tool owns its API.** A tool takes plain
  values or its own types and never reads a database layout. Mapping database
  records onto tool inputs is the orchestrator's job (or a test fixture's).
- **Results record their inputs.** An orchestrator writes, next to each result,
  the tags of the tools, the tag or commit of each database and the version of
  each external program it used.
- **Private stays behind the boundary.** Data flows from a private database into
  a private orchestrator or a private repository kept for results, never into a
  public repository, its CI or its logs, and neither do results computed from it
  ([data-and-security](data-and-security.md)).
- **One release order.** Tools release bottom up; an orchestrator moves its pins
  after the tools it uses are released.
- **Generic code moves down.** When an orchestrator's model would serve another
  repository, it moves into a tool (new or existing) and the orchestrator
  imports it; until then it is logged as an issue in the orchestrator.

## Bugs flow back to the tool

Wiring a tool into an orchestrator's pipeline is often where its bugs show up.
They are fixed in the tool, not in the orchestrator.

1. **File it in the tool.** Open a bug report in the tool repository with its
   issue form, labelled `bug` and the `area: <scope>` it touches
   ([planning](planning.md#issues), [labels](labels.md#rules)). A missing
   feature is a "gap in a lower package" issue instead.
2. **Reproduce it in public terms.** The report carries a minimal case built from
   public or synthetic inputs and the tool's tag. It never names the private
   orchestrator or database, and never attaches their data
   ([data-and-security](data-and-security.md#private-data)).
3. **Work around it in the orchestrator.** Keep the pin on the known tag, and put
   the workaround in one place with a comment linking the tool's issue, so it is
   found and removed later.
4. **Move the pin when the fix is released.** Once a tool release fixes it, the
   orchestrator moves its pin to that tag and deletes the workaround in the same
   pull request.

Why: the fix then reaches every consumer of the tool, and the orchestrator never
carries a private fork of it.
