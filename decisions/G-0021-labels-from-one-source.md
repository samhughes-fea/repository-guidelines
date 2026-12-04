# G-0021. Labels come from one source and a check keeps them used

**Decision.** Every repository uses the same label convention, the one
`implicit-geometry-kernel` showed works: one type label, `area: <scope>` labels
that match the commit scopes, review flags, closing labels. Each label has one
home. The shared labels, the shared areas (`area: docs-site`,
`area: examples`) and the `consumer-gap` flag are in `shared/labels.base.yml`.
A repository's area labels are made from its `scopes` in `repos.yml`, which now
give each scope its description, and its own labels, if it needs any, are its
`labels` there. The sync renders these values into the repository's
`label-sync.yml`; the repository carries no label file, and the sync deletes the
old `.github/labels.yml`. The label sync deletes any other label, also on a
weekly schedule. The shared pull request check gets a `labels` job that fails
until a pull request carries exactly one type label. The guidelines repository
follows the same convention.

**Why.** The maintainer asked for the geometry kernel's use of labels to become
the standard (2026-12-04). A review of the five tool repositories that day
found the convention in place but leaking: every repository had added
`area: examples` by hand and one `area: docs-site`; each `.github/labels.yml`
repeated its scopes from `repos.yml`; labels guessed by agents (`feat`,
`type:chore`, `refactor`, `test`, `testing`) were created on use and never
removed, because the label sync ran only when the label file changed; and
between a fifth and a third of recent pull requests had no type label. Scopes
and areas are one list, so they now have one home; drift is removed on a
schedule; and the one rule that was most often missed is checked.

**Follows.** [labels](../standards/labels.md) holds the rules;
[repo-profile](../standards/repo-profile.md) the `scopes` and `labels` values.
The `labels` job is not a required check; the maintainer adds
`conventional / labels` to a repository's `main` ruleset once it has run there
([github-settings](../standards/github-settings.md#rulesets)). A pull request
opened by a workflow that sets no label (the documentation audit's) shows the
check red until a label is added. The values stay in `repos.yml`, so the
generator can render them when it takes over the sync
([G-0019](G-0019-generator-is-the-delivery-path.md)).
