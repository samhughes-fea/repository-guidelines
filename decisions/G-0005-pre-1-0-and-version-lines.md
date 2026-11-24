# G-0005. Pre-1.0 until the maintainer decides; a repository may fix its version line

*Origin: implicit-geometry-kernel decision 0008.*

**Decision.** A repository stays below 1.0.0 while its public API is being worked
out; going to 1.0.0 is the maintainer's decision, never an agent's. A repository
may fix a version line in `.github/repo.yml` (for example the kernel stays on
`0.9`), which `release.yml` enforces.

**Why.** Pre-1.0 says honestly that the API may still change. A fixed line keeps
consumers' pins simple while that is true.

**Follows.** [versioning](../standards/versioning.md).
