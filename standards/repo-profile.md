# Repository profile

Each repository describes itself in `.github/repo.yml`. The synced workflows and
templates read their repository-specific values from this file, so the shared
files stay identical everywhere.

```yaml
# .github/repo.yml
profile: python-package          # python-package | data-repo
package: implicit_geometry_kernel # import name; omit for data-repo
version-line: "0.9"              # releases must match this prefix; omit for none
python: ["3.11", "3.12", "3.13"] # test matrix; first is the minimum
pypi: false                      # publish to PyPI from release.yml
docs-site: true                  # build and deploy GitHub Pages
plan-doc: docs/internal/REFACTOR_PLAN.md  # updated in every PR; omit if none
scopes:                          # Conventional Commit scopes = area labels
  - sdf
  - section
  - blade
system-packages: [libgeos-dev]   # apt packages CI installs
```

## Profiles

| Profile | For | Gets |
|---|---|---|
| `python-package` | An installable library | tests, docs, release, CodeQL, tool drift, PR title, label sync, Dependabot, issue forms |
| `data-repo` | A data catalogue such as reference-blades | data checks, PR title, label sync, Dependabot (Actions only), issue forms |

## Rules

- `scopes` lists the areas a change can touch. Each scope has an `area: <scope>`
  label in the repository's local labels, and the PR title check accepts only
  these scopes plus the shared ones (`release`, `deps`, `ci`, `docs-site`,
  `examples`).
- `version-line` is the rule from [versioning](versioning.md); `release.yml`
  refuses a version outside it.
- Change the profile in a pull request like any other file. The next sync uses it.
