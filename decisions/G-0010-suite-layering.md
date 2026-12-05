# G-0010. The repositories are layered; imports point down only

**Superseded by** [G-0022](G-0022-layer-order-lives-in-repos-yml.md).

**Decision.** implicit-geometry-kernel, then laminate-constitutive-model, then
shell-fem, then anisotropic-section-model (shell-fem in tests only), then 1d-fem.
A repository imports only those below it, and lower repositories stay generic.

**Why.** Each layer can be tested, released and reasoned about without the ones
above it.

**Follows.** [architecture](../standards/architecture.md#across-the-suite);
releases go from the bottom up.
