# G-0006. No private data or private names in public repositories

*Origin: implicit-geometry-kernel decision 0010 and the rules of the private
data repository.*

**Decision.** Public repositories hold no confidential inputs and name no private
project. Reference blades are read from a private checkout outside version
control; public CI never has access. Figures and summary results of our own models
are allowed.

**Why.** The repositories are public and the data includes restricted and NDA
material.

**Follows.** [data-and-security](../standards/data-and-security.md).
