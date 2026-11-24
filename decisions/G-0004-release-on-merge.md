# G-0004. Merging the release pull request makes the tag and release

*Origin: implicit-geometry-kernel decision 0013 (supersedes "tags are the
maintainer's").*

**Decision.** A pull request titled `chore(release): prepare X.Y.Z` prepares a
release. When it is merged, `release.yml` checks the rules, creates the tag,
builds the artefacts and makes the GitHub release. Nobody pushes a tag by hand
unless the workflow cannot run.

**Why.** Tags made by a checked workflow cannot drift from the code, and agents
can prepare releases without being able to tag them; merging stays the
maintainer's act.

**Follows.** [releasing](../standards/releasing.md).
