# G-0003. Tags name releases only and are permanent

*Origin: implicit-geometry-kernel decision 0011.*

**Decision.** A tag is `vX.Y.Z` or `vX.Y.ZrcN`, sits on the release commit on
`main`, equals `__version__`, has a dated changelog heading, and is never moved or
deleted. There are no working tags; unreleased work is pinned by commit SHA.

**Why.** Consumers pin tags. A tag that moves or names work in progress breaks the
promise a pin relies on.

**Follows.** [releasing](../standards/releasing.md); a tag ruleset restricts
updates and deletions.
