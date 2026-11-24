# G-0009. Public names are deprecated for a release before removal

*Origin: implicit-geometry-kernel API stability rules.*

**Decision.** A public name keeps working with a `DeprecationWarning` for at least
one release before it is removed or changed incompatibly.

**Why.** Consumers, including our own repositories, get one release to move.

**Follows.** [api-stability](../standards/api-stability.md).
