# G-0015. The owner is the only author

**Decision.** Every commit and pull request in every repository names the
repository owner as its only author. Agents commit as the owner's git identity
and add no co-author trailer, session or tool trailer, generated-by badge,
session link or attribution header. The `authorship` job of the shared
`pr-title` workflow checks the pull request body and the branch's commits.

**Why.** The maintainer chose it (2026-12-03): the owner reviews and answers for
every change, so the history should name one author.

**Follows.** [commits](../standards/commits.md#authorship) owns the rule; the
co-author footer is no longer allowed there, and pull requests no longer link
the session that made them ([pull-requests](../standards/pull-requests.md)).
Commits already on `main` are not rewritten.
