# Repository profile

A tool repository carries only the files GitHub must find in the repository
itself. Everything else, these standards included, lives in the guidelines
repository and is linked, not copied. Each repository's values are listed once,
in the guidelines repository's `repos.yml`, and rendered into its thin files by
the sync. A repository that is not listed there (a private one) keeps the same
values in its own file and renders them itself ([below](#a-repository-not-in-reposyml)).

```yaml
# repos.yml (guidelines repository)
implicit-geometry-kernel:
  profile: python-package          # python-package | data-repo
  layer: 1                         # place in the suite; imports only lower layers
  package: implicit_geometry_kernel # import name; omit for data-repo
  version-line: "0.9"              # releases must match this prefix; omit for none
  version-file: src/__init__.py    # where __version__ is; default src/<package>/__init__.py
  stable: false                    # true only after the maintainer decides on 1.0.0
  python: ["3.11", "3.12", "3.13"] # test matrix; first is the minimum
  pypi: false                      # the repository's release.yml adds a publish job
  docs-site: true                  # build and deploy GitHub Pages
  plan-doc: docs/internal/REFACTOR_PLAN.md  # updated in every PR; omit if none
  scopes:                          # Conventional Commit scopes = area labels
    sdf: Signed distance fields and CSG (sdf/)   # the area label's description
    section: One cross-section (section/)
  api:                             # turns on the public API check (api-stability.md#checks); omit until the repository has taken it up
    doors: [implicit_geometry_kernel, implicit_geometry_kernel.blade]  # its public modules; default the package
  labels: []                       # the repository's own labels, rare; never a shared one
  tests:                           # environment of the shared tests.yml; all optional
    gate-python: ["3.11"]          # versions a pull request and main test, the others nightly; default: ci.md#pull-request-fast-lane
    own-workflow: true             # the repository keeps its own tests.yml and the sync leaves it alone; default false (ci.md#a-tests-workflow-of-its-own)
    system-packages: [libgeos-dev] # apt packages
    setup: pip install "shapely==2.2.0"  # dependencies not on PyPI, before every install; sibling pins stay in the repository's requirements/*.txt (ci.md)
    install: pip install -c requirements/ci.txt -e ".[dev]"  # default: pip install -e ".[dev]"
    dist: loadgroup                # pytest-xdist's --dist; default worksteal (ci.md#workflow-hygiene)
    coverage: false                # default true (full runs, newest Python they test)
    coverage-floor: 78             # lowest total coverage a full run accepts; default 0 (none)
    core-install-skip: [implicit_geometry_kernel.plotting]  # modules of optional extras
    examples-shards: 4             # parallel examples jobs; default 1 (testing.md#examples)
    test-shards: 3                 # parallel jobs per Python version in a full run; default 1 (ci.md#splitting-the-full-run)
```

## What a repository carries

| File | Why it must be in the repository | Kept in step by |
|---|---|---|
| `.github/workflows/pr-title.yml`, `label-sync.yml` | GitHub runs only workflows in the repository; each is a few lines calling the shared `reusable-*.yml` | the sync |
| `.github/workflows/release.yml`, `codeql.yml`, `tests.yml` (python-package) | as above, with the repository's values as inputs | the sync |
| `.github/workflows/api.yml` (python-package with an `api` value) | as above | the sync |
| `.github/workflows/rules.yml` (python-package) | as above; how each check reports is `checks` in `repos.yml`, one value for all repositories | the sync |
| `.github/ISSUE_TEMPLATE/`, the pull request template | GitHub reads them only from the repository (or a public `.github` repository) | the sync |
| `.github/dependabot.yml` | GitHub reads it only from the repository | the sync |
| `CODE_OF_CONDUCT.md`, `SECURITY.md` | community files GitHub shows from the repository | the sync (`SECURITY.md`: its shared block) |
| `AGENTS.md` | the entry point for agents ([agents](agents.md)); a short shared block linking these standards, then the repository's own rules | the sync (shared block only) |
| `CLAUDE.md` | loads `AGENTS.md` into a Claude Code session ([agents](agents.md#files)) | the sync (the import line only) |
| `SCOPE.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, `docs/decisions/`, workflows for checks only it needs | the repository's own | the repository |

A repository does not carry copies of these standards, a `.github/repo.yml` or
a label file; the sync deletes them where an earlier version had them. Its
labels are its values here ([labels](labels.md)).

## Profiles

Each [repository type](repo-types.md) maps to one profile.

| Profile | Types | Gets |
|---|---|---|
| `python-package` | tool, orchestrator | the common files, plus `release.yml`, `codeql.yml`, `tests.yml`, `rules.yml`, `api.yml` (with an `api` value) and Dependabot for Actions and `requirements/` |
| `data-repo` | database | the common files, plus Dependabot for Actions |

The guideline repository has no profile: it is the source of the sync.

## Rules

- `scopes` lists the areas a change can touch, each with a one-line description.
  Each scope becomes an `area: <scope>` label with that description, and the PR
  title check accepts only these scopes plus the shared ones (`release`, `deps`,
  `ci`, `docs-site`, `examples`); a new area is one new line here
  ([labels](labels.md)).
- `version-line` is the rule from [versioning](versioning.md); `release.yml`
  refuses a version outside it.
- A value changes in a pull request to `repos.yml`; the sync then opens the
  pull request that updates the repository's files.
- `version-file` is needed only where the package folder is not
  `src/<package>/` (a `package-dir` mapping); `release.yml` reads `__version__`
  there.
- `api.doors` lists the modules other repositories may import from. It is here, not in
  the repository, because the check of every other repository reads it
  ([api-stability](api-stability.md#doors)).
- `python` and `tests` are the inputs of the shared `tests.yml`; nothing else about
  the checks varies between repositories ([ci](ci.md#the-standard-checks)).

## A repository not in repos.yml

A private repository is not listed in `repos.yml`: its name, values and the
sync's diffs would show in this public repository and its run logs
([repo-types](repo-types.md)). It keeps the same values in its own
`.github/standard.yml`, a `repos.yml` entry plus three keys:

```yaml
# .github/standard.yml (the private repository)
repo: my-pipeline        # its name
owner: samhughes-fea
private: true            # no codeql.yml or private-words.yml (below)
profile: python-package
package: my_pipeline
# ... the other keys of a repos.yml entry
```

From a checkout of this repository, render its files with:

```bash
python scripts/render.py --values ../my-pipeline/.github/standard.yml --target ../my-pipeline
```

and open the pull request by hand; `--check` reports drift without writing. Do
it when the standard releases a version, as the sync does for the listed ones.

- With `private: true` it gets every file of its profile except `codeql.yml`
  (code scanning of a private repository needs GitHub Advanced Security) and
  `private-words.yml` (its text is not public); the render deletes them if they
  are there.
- Its `rules.yml` leaves out the check on published blades, which guards public
  files.
- `layer` is not needed: nothing imports a private orchestrator, and the order
  of the tools it pins is theirs.
