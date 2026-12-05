# Repository profile

A tool repository carries only the files GitHub must find in the repository
itself. Everything else, these standards included, lives in the guidelines
repository and is linked, not copied. Each repository's values are listed once,
in the guidelines repository's `repos.yml`, and rendered into its thin files by
the sync. A repository that is not listed there (a private data repository, for
example) writes the same files by hand with its values filled in.

```yaml
# repos.yml (guidelines repository)
implicit-geometry-kernel:
  profile: python-package          # python-package | data-repo
  layer: 1                         # place in the suite; imports only lower layers
  package: implicit_geometry_kernel # import name; omit for data-repo
  version-line: "0.9"              # releases must match this prefix; omit for none
  stable: false                    # true only after the maintainer decides on 1.0.0
  python: ["3.11", "3.12", "3.13"] # test matrix; first is the minimum
  pypi: false                      # the repository's release.yml adds a publish job
  docs-site: true                  # build and deploy GitHub Pages
  plan-doc: docs/internal/REFACTOR_PLAN.md  # updated in every PR; omit if none
  scopes:                          # Conventional Commit scopes = area labels
    sdf: Signed distance fields and CSG (sdf/)   # the area label's description
    section: One cross-section (section/)
  labels: []                       # the repository's own labels, rare; never a shared one
  tests:                           # environment of the shared tests.yml; all optional
    system-packages: [libgeos-dev] # apt packages
    setup: pip install "shapely==2.2.0"  # dependencies not on PyPI, before every install
    install: pip install -c requirements/ci.txt -e ".[dev]"  # default: pip install -e ".[dev]"
    coverage: false                # default true (newest Python)
    coverage-floor: 78             # lowest total coverage a full run accepts; default 0 (none)
    core-install-skip: [implicit_geometry_kernel.plotting]  # modules of optional extras
```

## What a repository carries

| File | Why it must be in the repository | Kept in step by |
|---|---|---|
| `.github/workflows/pr-title.yml`, `label-sync.yml` | GitHub runs only workflows in the repository; each is a few lines calling the shared `reusable-*.yml` | the sync |
| `.github/workflows/release.yml`, `codeql.yml`, `tests.yml` (python-package) | as above, with the repository's values as inputs | the sync |
| `.github/ISSUE_TEMPLATE/`, the pull request template | GitHub reads them only from the repository (or a public `.github` repository) | the sync |
| `.github/dependabot.yml` | GitHub reads it only from the repository | the sync |
| `CODE_OF_CONDUCT.md`, `SECURITY.md` | community files GitHub shows from the repository | the sync (`SECURITY.md`: its shared block) |
| `AGENTS.md` | the entry point for agents ([agents](agents.md)); a short shared block linking these standards, then the repository's own rules | the sync (shared block only) |
| `SCOPE.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, `docs/decisions/`, workflows for checks only it needs | the repository's own | the repository |

A repository does not carry copies of these standards, a `.github/repo.yml` or
a label file; the sync deletes them where an earlier version had them. Its
labels are its values here ([labels](labels.md)).

## Profiles

Each [repository type](repo-types.md) maps to one profile.

| Profile | Types | Gets |
|---|---|---|
| `python-package` | tool, orchestrator | the common files, plus `release.yml`, `codeql.yml`, `tests.yml` and Dependabot for Actions and `requirements/` |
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
- `python` and `tests` are the inputs of the shared `tests.yml`; nothing else about
  the checks varies between repositories ([ci](ci.md#the-standard-checks)).
