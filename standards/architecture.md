# Architecture

## Inside a repository

- **Down-only imports.** Subpackages form layers; a layer imports only layers below
  it. The repository's `ARCHITECTURE.md` draws its layers and a test
  (`tests/test_import_boundary.py`) enforces them.
- **Extras are not layers.** Optional dependencies (plots, CAD, Gmsh, YAML) are
  imported lazily at the call site, so a core install imports every non-plotting
  module. Core code never imports matplotlib.
- **Size.** At most three levels: package / subpackage / module; a repository that
  needs a fourth somewhere records why in its own decision. Aim for modules under
  about 400 lines and subpackages under about 12 modules; split inside the owning
  folder. A module never passes 1,000 lines, not counting lines that are only a
  comment ([G-0031](../decisions/G-0031-public-api-and-doors.md)); the
  [API check](api-stability.md#checks) measures that. The documentation
  convention's layout detector measures the depth; with the `src/` layout this
  limit is `layout.depth_max: 3` in the repository's `.docs-policy.yml`
  ([G-0018](../decisions/G-0018-standard-chooses-convention-measures.md)).
- **Doors.** A directory is entered through the `__all__` of its `__init__.py`
  ([api-stability](api-stability.md#doors)).
- **Mirrors.** `docs/`, `tests/` and `examples/` mirror `src/<package>/` where they
  exist.
- **One way to do a thing.** A computation has one implementation; others call it.

## Across the suite

The tool repositories are layered too; how tools, databases, orchestrators and
the guideline repository depend on each other is in
[repo-types](repo-types.md#dependency-direction). Each tool's layer is its
`layer` value in `repos.yml` (1 is the bottom), and imports point down only.
A test checks that every sibling a repository installs in CI sits in a lower
layer.

- **A tool stays generic:** its `src/` and `tests/` never name or special-case a
  downstream project, meaning a tool in a higher layer or an orchestrator. Tools in a
  lower layer or the same one don't count.
  Something a consumer has to compute on top of a lower repository is a gap in
  the lower repository, logged there as an issue.
- `rules / downstream-names` reports such a name in `src/` or `tests/`
  ([ci](ci.md#rule-checks)). It takes the layers and the public orchestrators from
  `repos.yml`, and leaves out `tests/test_import_boundary.py`, which lists the
  packages it forbids.
- Plug-in seams: an upper repository defines a protocol and a lower one provides
  the default implementation, rather than hard-wiring.

## Dependencies

- Few, well-maintained runtime dependencies. NumPy everywhere; anything else is
  argued for in the pull request that adds it.
- Runtime dependencies use lower bounds only; CI requirement files pin exact
  versions and Dependabot moves them.
- Sibling repositories are pinned by release tag ([releasing](releasing.md#pinning)).
- System libraries and external programs (for example GEOS, a mesher or a solver) are documented in the U manual's install
  page and listed in the repository's `tests` values in `repos.yml` ([ci](ci.md#the-standard-checks)).
