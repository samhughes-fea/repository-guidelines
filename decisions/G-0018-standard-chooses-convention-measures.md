# G-0018. The standard chooses; a convention measures

**Decision.** Where a dimension of code health has a convention in
`conventions/` (today: documentation), the convention owns every rule its
detectors check, and the standard's page for that dimension holds only the
choices made for these repositories on top of it, linking the convention for the
rest. Where the two meet, the standard's choice is written as values in the
repository's policy (`.docs-policy.yml`), never as a second rule in prose.

For documentation: the U/R/V/D manuals stay ([G-0007](G-0007-one-docs-home-udrv.md)).
The convention's page types (tutorial, howto, reference, explanation) are the
kinds of page inside them: U holds tutorials, how-to guides and the API
reference, each in its own folder (`docs/u/howto/`); R, V and D hold explanation
pages. Folder depth is measured by the convention's layout detector, with the
limit [architecture](../standards/architecture.md) sets.

**Why.** The two were written apart and disagreed (docs folders, folder depth),
so a repository adopting the documentation audit could not satisfy both. A rule
with a detector is the one that gets checked, so it is the one that should be
written down once; the standard adds only what is a choice, not a measurement.

**Follows.** [documentation](../standards/documentation.md#page-types) and
[architecture](../standards/architecture.md) link the convention instead of
restating it. A new convention (testing, commits) takes over the matching rules
from its standard page in the same pull request that adds it.
