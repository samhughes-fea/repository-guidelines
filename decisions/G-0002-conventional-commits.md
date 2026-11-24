# G-0002. Commits follow Conventional Commits

*Origin: implicit-geometry-kernel decision 0012.*

**Decision.** Every commit on `main` follows Conventional Commits 1.0. Pull
requests are squash-merged, the PR title becomes the commit, and CI checks the
title against the repository's scopes.

**Why.** History that says what kind of change each commit is, and where, can be
read, searched and turned into release notes without opening every diff.

**Follows.** [commits](../standards/commits.md). Scopes match area labels. A `!`
marks a breaking change and only follows a release of deprecation warnings.
