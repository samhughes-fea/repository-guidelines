# G-0006. No private data or private names in public repositories

*Origin: implicit-geometry-kernel decision 0010 and the rules of the private
data repository.*

**Decision.** Public repositories hold no confidential inputs and name no private
project. Private data is read from a checkout of a private database repository,
outside version control; public CI never has access. Figures and summary results of our own models
are allowed.

**Why.** The repositories are public and some of the data is confidential.

**Follows.** [data-and-security](../standards/data-and-security.md).

Superseded in part by [G-0032](G-0032-results-from-private-data-stay-private.md) (results of our own models).
