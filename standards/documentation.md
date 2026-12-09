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
| **V**, validation | The code against closed forms, independent computations or published data, with the tolerance and the test that keeps it in CI ([local V&V](verification_and_validation/local.md)) | New theory |
| **D**, development | Architecture, workflow, testing, CI, releases, decisions, roadmap, bug log, feature log, tracker | User instructions |

Each manual has an index page (`docs/u/index.md`, `docs/r/index.md`, ...) with a
table of its documents keyed U0, R1, V1, D1. A page is cited by key, [R1], and an
equation by number, (R1.4). D links to this standard for anything shared rather
than restating it.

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
- **Example gallery.** The examples index is a grid of cards, grouped by topic,
  each with the example's committed figure, a one-line finding and a link. The
  example READMEs stay the source; the gallery links to them.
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

A bug log entry is written **when the defect is found**, not after the patch:

| When | Required fields |
|---|---|
| Found | Next ID; index row **Open**; **Symptom**; **Evidence** (figure, input, test, metric); issue |
| Fix in hand | **Root cause**; **Fix** (behaviour and files); tests or figures named |
| Resolved | Status **Fixed**; **Verification** (the test or figure that proves it); PR; release |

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
