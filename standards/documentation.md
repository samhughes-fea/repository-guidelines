# Documentation

Each repository has **one documentation home**: its Sphinx site on GitHub Pages,
built from the Markdown under `docs/` and the docstrings. There is no wiki and no
second copy of the manual. Markdown elsewhere in the repository is a signpost: a
few lines and a link to the manual page.

## The four manuals

The site is four manuals, after Code_Aster's U/R/V/D structure.

| Manual | Holds | Does not hold |
|---|---|---|
| **U**, use | Install, tutorials, how-to guides, API reference, defaults, errors, limits | Derivations (cite R) |
| **R**, reference | Definitions, assumptions and equation-by-equation derivations of every formula the code evaluates; the implementing function; limits | Usage recipes, evidence |
| **V**, verification and validation | The code against closed forms, independent computations, published studies or measurements, each case naming its [kind of evidence](verification_and_validation/README.md#kinds-of-evidence), with the tolerance and the test that keeps it in CI ([local V&V](verification_and_validation/local.md)) | New theory |
| **D**, development | Architecture, workflow, testing, CI, releases, decisions, roadmap, bug log, feature log, tracker | User instructions |

Each manual has an index page (`docs/u/index.md`, `docs/r/index.md`, ...) with a
table of its documents keyed U0, R1, V1, D1. A page is cited by key, [R1], and an
equation by number, (R1.4). D links to this standard for anything shared rather
than restating it.

New theory meant for a paper enters a tool, code and manual pages together, only once
the paper is submitted ([data-and-security](data-and-security.md#unpublished-paper-work)).

A small repository may start with U and D only, adding R and V when it has
theory to derive and results to validate.

## Page types

What a page is, which symbols it must name and how coverage is measured belong
to the [documentation convention](../conventions/documentation/spec.md), which
the documentation audit checks ([G-0018](../decisions/G-0018-standard-chooses-convention-measures.md)).
The manuals hold its page types like this:

| Manual | Page types | Folders |
|---|---|---|
| U | tutorial, howto, reference | `docs/u/tutorial/`, `docs/u/howto/`, `docs/u/reference/` |
| R | explanation (theory) | `docs/r/` |
| V | explanation (evidence) | `docs/v/` |
| D | explanation and howto, for maintainers | `docs/d/` |

A repository that runs the audit sets `scope.docs_root: docs` in its
`.docs-policy.yml`.

## Navigation

A reader arrives with a task, not a manual key. Every site gives them a way in:

- **Start here.** The landing page offers two to four reading paths for the
  package's main tasks (for example, a first model, a full workflow, choosing a
  method, checking a result), each a short ordered list of U, R and V pages. The
  cards for the four manuals follow.
- **Choosers.** Where the package offers alternatives for one job (element types,
  solvers, theories, criteria), one U page compares them in a table: what each is,
  when to use it, its known weaknesses, and links to its R and V pages and its API
  entry. Choosing should not need the derivations.
- **Links both ways.** Each R document links to the V document that checks it and
  to the API entries that implement it; each V document links back to its R
  document; a docstring may cite its R document by key, [R3]. A reader can move
  from theory to evidence to code in one click each way.
- **Example gallery.** The worked examples part of the site is a grid of cards,
  grouped as the example folders are, each with the example's committed figure, a
  one-line finding and a link to its summary page
  ([worked examples](#worked-examples)).
- **Notation and glossary.** R0 lists every symbol and also expands every
  abbreviation the manuals use, so a reader can look up a term without searching.
- **Kinds in the API reference.** Each object in the API reference carries a
  coloured label naming its kind, in its signature and in the page's contents list,
  so a long page can be scanned by kind:

  | Label | Object |
  |---|---|
  | `mod` | a module (its heading) |
  | `class` | a class |
  | `abc` | an abstract base class or interface, to subclass rather than call |
  | `dataclass` | a plain record of values, such as a result container |
  | `enum` | an enumeration |
  | `exc` | an exception class |
  | `alias` | the same object under a second public name |
  | `meth` | a method |
  | `cmeth`, `smeth` | a class method (often an alternate constructor) or a static method |
  | `func` | a module-level function |
  | `prop` | a computed property |
  | `attr` | a stored attribute |
  | `data`, `const` | a module-level value; `const` for an upper-case constant |
  | `deprecated` | a deprecated name, whatever its kind, with the version it goes ([api-stability](api-stability.md)) |

  The kind is read from the object itself when the site is built (its type, its
  base classes, whether it is abstract, a dataclass, an enum, a classmethod, or
  marked deprecated), never written by hand, so a label cannot go stale. The labels
  are styling: the reference reads the same without them.

- **Sequence.** Pages within a manual are ordered by key, so the theme's
  previous and next links read the manual in order, and each page links to its
  source for editing.

Why: a reader who cannot find the page leaves with the wrong answer or none, and
the same layout in every repository lets them carry what they learnt from one site
to the next.

## R documents

Every R document has eight parts, in order: problem; definitions and assumptions;
derivation; algorithm; implementation; limits; verification; references.

In the derivation:

- Start from a stated definition or a cited result, never from the final formula.
- One step per numbered equation; the sentence between two equations names the
  operation (substitute (R1.3), expand, use the definition of the centroid).
- Mark every approximation where it enters, with its order and validity range.
- End each result with the function that implements it and a check against a
  limiting case; list the check in the V manual.
- Name every symbol at first use and add it to the notation page, R0.

## Writing

- Complete sentences, British academic register (centre, modelling, labelled),
  units stated, symbols defined at first use. No marketing words.
- **Transparency.** The manual answers what any reader might ask: install extras,
  defaults, errors, limits, performance, how to cite, stability, internals,
  testing, roadmap, defect history, governance.
- Internal pages (maintainer notes, plans, reports) start with a one-line
  **Audience: internal** banner.

## Equations

Inline maths is `$…$`. A numbered display is an `equation*` block with a `\tag`
carrying the document key (Sphinx wraps `$$…$$` that contains `\\` in `split`,
where `\tag` is not allowed). Follow each display with a sentence naming every
symbol not yet defined.

```tex
\begin{equation*}
\mathbf{x}_B = \mathbf{Q}(\theta)\,\mathbf{x}_S
\tag{R1.4}
\end{equation*}
```

## Citations

Cite with `{cite:t}` or `{cite:p}` against `docs/references.bib`
(sphinxcontrib-bibtex); the bibliography is printed once, in R0. Every `.bib`
entry is cited somewhere.

## Figures

- A manual figure is a MyST `{figure}` whose caption starts **Figure R1.1.**, says
  what is shown and names the example script that draws it.
- **Example figures are committed** (PNG) and embedded in the example's README.
  Commit a regenerated PNG only when the example's subject changed, because font
  rendering differs between machines.
- Never commit generated meshes or large exports (STL, OBJ, VTK); a script makes
  them.
- Diagrams are mermaid in the Markdown, one diagram per idea.

## Worked examples

A worked example is a script that solves one problem end to end and checks the
answer against a reference. Every tool repository has them; they are the
quickest way into the package and part of its evidence. A database may have them
too, to show how its designs are built through the tools
([repo-types](repo-types.md#database)); the rules below hold for it as well,
with its data folders in place of `src/`.

### Where they live

- **`examples/` beside `src/`.** Each group is a subdirectory, and each example a
  folder in it: `examples/<group>/NN_name/` holding the script, its `README.md`
  and `figures/`. Shared helpers go in `examples/_shared/`.
- **One number per example.** `NN` is unique in the repository and never reused.
  An example that moves to another group keeps its number. One that moves to
  another repository takes that repository's next number, and the index keeps a
  line saying where it went. Why: V documents, issues and bug-log entries cite an
  example by number.
- **One index.** `examples/README.md` lists every example by group: number, title,
  what it shows, its reference and what it needs (an optional extra, an external
  program, a database checkout). The docs site's gallery is built from the same
  list.
- **Run order.** `examples/run_all.py` finds the scripts in every group folder
  ([testing](testing.md#examples)).

### The README

Each example's `README.md` opens with its title and finding, then a
**Repositories used** table, then the model, the results against the reference
with the tolerance, how to read the figure, and the limits.

The Repositories used table names every other repository the example needs:

| Repository | Role | Version | What this example takes from it |
|---|---|---|---|
| a lower-layer tool | input | its tag | the mesh, laminates or sections it builds |
| an external program | reference | its version | the results compared against |
| the reference-design database | data | a tag or commit | the design, by catalogue key |

- **input:** the example cannot run without it; it is a dependency of the package
  or of its `examples` extra, pinned as the [ci](ci.md) standard says.
- **reference:** a second model whose results the example compares against.
- **data:** a database checkout; the example skips without it.

List a name under the repository that owns it, not the module it was imported
from: a class one tool re-exports from another is listed under the other. A
test parses each example and its `_shared` helpers and fails when the table
leaves out a suite repository the code imports, or lists one it does not. Why:
a reader can tell from the top of the page what else to install and where each
part of the answer comes from.

An example imports only repositories in lower layers than its own
([repo-types](repo-types.md)). A number that needs two tools (a beam model
against a shell model of the same structure) is a cross-tool check: it is
global and belongs in the orchestrator, not in either tool
([verification and validation](verification_and_validation/README.md#which-one-a-check-is)).

### Reference designs

An example on a public reference design reads the design from the
reference-design database by its catalogue key, never by a path written into the
script. It builds the design the way the suite does: the geometry tool makes the
geometry and mesh from the design's definition, the ply book tool makes the
laminates from its layup, and the example's own tool takes both. Files the
database derived with another program (section properties, a reduced profile)
are references to compare against, never inputs. Results computed from the
database's files stay private
([data-and-security](data-and-security.md#private-data)), so such an example's figure
and summary show its method and the published numbers, and the computed values
appear only on the reader's own run. Why: every tool then models the same design
from the same definition, and a difference between tools is a modelling
difference, not an input one.

### On the docs site

- **Worked examples.** One summary page per example, grouped as the folders are:
  the finding, the figure, the result against its reference, the Repositories
  used table, and a link to the full README and script. A short README may be
  included whole (a MyST `include`) instead. The summaries sit under the U
  manual's examples page, which holds the gallery.
- **V manual.** An example that checks against a reference adds a row to the V
  document for what it verifies: computed value, reference, tolerance and pass or
  fail. The numbers come from the example's saved results and are re-checked when
  the site is built, never typed by hand.

Why: the README is the full walkthrough for someone running the example; the
summary lets a reader of the manual see the result, and the V row makes the
example part of the evidence.

## Docstrings and the API reference

- NumPy style. Every public name has a docstring with Parameters, Returns, Raises
  and units.
- The API reference is generated by `sphinx.ext.autodoc`; prose pages link to it
  and never copy a docstring.
- `interrogate` reports public docstring coverage in CI.

## Build checks

`sphinx-build -W` (warnings are errors), `nitpicky` for cross-references, a link
check, and doctests where pages show code. `docs.yml` deploys `main` to Pages.

## Bug and feature logs

The D manual holds the curated records; GitHub Issues stays the live tracker.

| Record | Where | ID |
|---|---|---|
| Bug log | D manual, one table per area | `<AREA>-nnn`, e.g. `SG-004` |
| Feature log | D manual | `FD-nnn` |
| Tracker | D manual, generated from Issues at docs build | issue number |

Every defect gets a numbered issue before its fix
([workflow](workflow.md#1-issue)). Its bug log entry goes in **with the fix, or within
a week of the issue**, whichever is sooner. An entry made before the fix is **Open**
and is filled in as the work goes on; one made with the fix carries every row at once.

| When | Required fields |
|---|---|
| Found | Next ID; index row **Open**; **Symptom**; **Evidence** (figure, input, test, metric); **Affected versions** (as far as known); **Effect on results**; issue |
| Fix in hand | **Root cause**; **Fix** (behaviour and files); **Affected versions** and **Effect on results** confirmed; tests or figures named |
| Resolved | Status **Fixed**; **Verification** (the test or figure that proves it); PR; release |
| Resolved, when the fault gave a wrong result | Also **Why the tests missed it**, **Similar code** and **Check that now catches it** |

- **Affected versions:** the first and last release with the fault, such as
  `v0.3.0 to v0.5.1`, or `unreleased` when no release has it. Write `not yet
  known` until the root cause gives the first one.
- **Effect on results:** which outputs are wrong, for which inputs, by how much and
  in which direction, or `none` (a crash, a wrong message). Why: someone holding
  old results can tell from the entry whether to run them again. Give it from
  public or synthetic inputs, never as a private result
  ([data-and-security](data-and-security.md#private-data)).
- **Why the tests missed it:** the gap itself (no test of that input range, a
  tolerance too wide, a reference with the same mistake), not only "no test".
- **Similar code:** where else the same mistake could be (a copied formula, a sister
  element, another tool), and whether it is there. A fault found there gets its own
  issue.
- **Check that now catches it:** the test, assertion or CI check by name. It
  fails on the code before the fix, and covers the gap rather than the one
  reported input.

New entries carry these fields. Entries made before this rule, open or closed, need not
be filled in.

`rules / bug-log-fields` reports a new entry that leaves out a field its status asks
for ([ci](ci.md#rule-checks)). It reads a field as a bold label at the start of a line
(`**Symptom.**`) or a heading (`### Symptom`), named as in the table. It does not
check the release, which is not known before it is made.

Closed entries are never deleted; a wrong first diagnosis is struck through or
narrated. A follow-on of the same mechanism updates the same ID; a distinct
symptom gets a new one. An intended design change is not a bug.

Every tool repository has a bug log from its first release, even an empty one:
a Markdown page under `docs/` whose file name contains `bug_log`, usually
`docs/d/D<n>_bug_log.md`; where each area has its own log, its pages sit in a
folder of that name, such as `docs/d/D7_bug_log/<area>.md`. A pull
request labelled `bug` changes a bug log page, and the shared check
`conventional / bug-log` fails it otherwise. A fix to CI or tooling only is not
a defect in the package: it takes the `maintenance` label, not `bug`. The
settings audit reports a repository with no bug log page.

## Repository files

| File | Role |
|---|---|
| `README.md` | What the package is, install, a minimal example, a figure, links to the manual |
| `LICENSE` | MIT, `Copyright (c) <year> Sam Hughes`; every repository, public or private, of every type |
| `CHANGELOG.md` | [versioning](versioning.md#changelog) |
| `CITATION.cff` | How to cite; version and date updated at each release |
| `SECURITY.md`, `CODE_OF_CONDUCT.md` | Synced community files |
| `docs/README.md` | Map of the docs tree |
| `src/**/README.md` | Ten to thirty lines: purpose, key imports, links |

Package metadata names the same licence. In `pyproject.toml`, use the SPDX form
`license = "MIT"` with `license-files = ["LICENSE"]` (PEP 639; needs
`setuptools>=77`), and no `License ::` classifier, which PEP 639 forbids next to
it. In `package.json`, `"license": "MIT"`, private packages included.

### README badges

One line of badges sits directly under the README's title, in this order. A
badge shows a fact a reader would otherwise have to look up; it is not
decoration. Each one links to the thing it reports.

| Badge | Source | Links to | When |
|---|---|---|---|
| tests | `tests.yml` workflow badge on `main` | the workflow's runs | always |
| coverage | the coverage service's badge for `main` | the coverage report | once the repository uploads coverage |
| CodeQL | `codeql.yml` workflow badge on `main` | the workflow's runs | always |
| docs | `docs.yml` workflow badge on `main` | the Pages site | with a docs site |
| docs audit | `doc-audit.yml` workflow badge on `main` | the workflow's runs | once the docs audit is adopted |
| release | shields.io `github/v/tag`, `sort=semver` | the releases page | always |
| Python | shields.io `python/required-version-toml` on `pyproject.toml` | `pyproject.toml` | with a `pyproject.toml` |
| licence | shields.io `github/license` | `LICENSE` | always |
| Ruff | Ruff's own endpoint badge | Ruff | when Ruff lints the code |
| DOI | the archive's DOI badge | the DOI | once a release is archived (Zenodo) |
| PyPI | shields.io `pypi/v` | the PyPI page | only if the package publishes to PyPI |

- Use dynamic badges, never a hand-written version, Python range or licence
  name: they go stale.
- A repository that tags more than one package filters the release badge to
  its own tag prefix (`filter=standard-v*`).
- A badge whose source does not exist yet (no coverage upload, no archive) is
  left out until it does, not shown broken.
- No vanity badges: stars, forks, downloads, last commit, "made with".
- A badge never names, links to or reads from a private repository; a public
  README shows only public sources.
- A private repository uses the same set, minus badges its services cannot
  read (shields.io and Pages cannot see a private repository).
