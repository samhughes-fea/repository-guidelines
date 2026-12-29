# G-0032. Results computed from private data stay private

**Decision.** A result computed from private or commercially sensitive data never
goes in a public repository. This covers summary results, and results for a
published design when they were computed from a private database's files. They go
in a private repository kept for results. It replaces the last sentence of
[G-0006](G-0006-no-private-data.md), which allowed figures and summary results of
our own models for any design. Results from public or synthetic inputs alone, and
numbers quoted from a design's published sources, stay allowed.

A private design never enters a tool's tests or examples, not even a skipped one. They
may read a published design from a local database checkout. This narrows
[G-0017](G-0017-boundaries-between-repository-types.md), which let them read a checkout
without saying which designs.

**Why.** The maintainer ruled it (2026-12-29). G-0006 and the data and security
page allowed summary results, while
[G-0026](G-0026-public-reference-designs-can-be-local.md) kept every number
computed from the reference-design database private, so the two gave different
answers for the same number. A summary can also give away the input it came from.

**Follows.** [data-and-security](../standards/data-and-security.md#private-data)
owns the rule. G-0026 stands unchanged: this record makes its rule on computed
numbers the general one. [G-0008](G-0008-example-figures-committed.md) still has
example figures committed, for examples with public or synthetic inputs. The
scripts that compute a private result may be public; what they compute may not.
