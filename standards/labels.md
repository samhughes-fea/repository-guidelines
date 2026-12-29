# Labels

Every repository uses the same labels, kept in files and applied to GitHub by
the `label-sync` workflow. A label made by hand on GitHub is deleted on the next
sync (on a change, and weekly), so the files are the one home of every label
([G-0021](../decisions/G-0021-labels-from-one-source.md)).

| Labels | Home | Applied by |
|---|---|---|
| Type, flag, closing and shared area labels | `shared/labels.base.yml` in the guidelines repository | the shared `label-sync`, read at run time |
| The repository's area labels, `area: <scope>` | its `scopes` in the guidelines repository's `repos.yml`, each with the label's description ([repo-profile](repo-profile.md)) | the shared `label-sync`, from the values the sync renders into the repository's `label-sync.yml` |
| Labels of the repository's own (rare) | its `labels` in `repos.yml`: a list of `name`, `color`, `description` | as above |

A repository carries no label file of its own; the sync deletes an old
`.github/labels.yml`. A repository that is not in `repos.yml` (a private one)
keeps the same values in its own `.github/standard.yml` and renders its
`label-sync.yml` from it ([repo-profile](repo-profile.md#a-repository-not-in-reposyml)). A label never appears
in two of these places; the label sync fails if it does.

## Rules

- **One type label** on every issue and pull request: `bug`, `enhancement`,
  `documentation`, `maintenance` or `dependencies`. Issue forms, Dependabot and
  the sync set it; the shared pull request check (`conventional / labels`) fails
  until a pull request has exactly one. Change it when a pull request changes
  kind. A release pull request is `maintenance` plus the `release` flag.
- **Area labels**, `area: <scope>`, for each part of the code the change
  touches, one per scope the commit could name. The scopes are the
  repository's commit scopes ([commits](commits.md)), so a title
  `fix(mesh): ...` goes with `area: mesh`. `area: docs-site` and `area: examples`
  are shared, as are their commit scopes. Dependency updates and pure CI changes
  need no area.
- **Flags**, whenever they apply:

| Flag | Means |
|---|---|
| `deprecation` | Retires a public name; adds the warning and the stability table row |
| `golden-change` | Moves golden numbers on purpose; the changelog says why |
| `breaking` | Removes or changes a public name (after the deprecation release) |
| `internal-breaking` | Removes or changes a name that only an inner directory offers ([api-stability](api-stability.md#changing-an-inner-name)) |
| `full-ci` | Run every test on every Python version on this pull request ([fast lane](ci.md#pull-request-fast-lane)) |
| `release` | The release pull request, or the release plan issue |
| `needs-decision` | Waiting on the maintainer; removed once their answer is recorded ([planning](planning.md#decisions)) |
| `consumer-gap` | Something a consumer computes, converts or refuses on top of this package; the "gap in a lower package" form sets it, and the fix closes the gap here ([repo-types](repo-types.md#bugs-flow-back-to-the-tool)) |
| `good first issue` | Small and self-contained, for a new contributor |

- **Closing labels**: `duplicate`, `wontfix` (link `SCOPE.md` when out of scope),
  `question`.
- **Use only labels that exist.** Adding a label that does not exist creates it
  on GitHub (grey, no description), and the next sync deletes it again with its
  uses. A missing area is a new scope in `repos.yml`; a missing kind is a change
  to this page.
- Agents apply labels when they open an issue or pull request, in the same step,
  and remove `needs-decision` only after recording the maintainer's answer.

## Using them

- **Find work by label.** The roadmap project and issue searches filter on them:
  `label:needs-decision` is the maintainer's queue ([planning](planning.md)),
  `label:consumer-gap` the gaps consumers are waiting on, `label:"area: mesh"`
  one part of the code.
- **Check by flag.** `breaking`, `deprecation` and `golden-change` say what to look at
  first, and which changes may need the maintainer's yes
  ([merging](pull-requests.md#merging)); `full-ci` widens the test run.

## Colours

Type labels keep GitHub's default colours; all `area:` labels share one pale
colour (`fef2c0`); review flags are red-pink (`e99695`); `needs-decision` is
yellow (`fbca04`); `release` is green (`0e8a16`); `consumer-gap` is pale blue
(`bfd4f2`).
