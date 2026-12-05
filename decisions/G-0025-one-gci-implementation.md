# G-0025. Every mesh convergence study uses convergence_verification_program

**Decision.** Every grid or mesh convergence study in a tool or an orchestrator
computes its observed order, extrapolated value and grid convergence index (GCI)
with [convergence_verification_program](https://github.com/samhughes-fea/convergence_verification_program),
pinned to a release tag, instead of carrying its own copy of the method. The
program follows Celik et al. (2008), the procedure ASME V&V 20 adopts. It is a
tool in its own right: it imports no sibling, so it sits in layer 1. A tool whose
public API runs a convergence study takes it as an optional `convergence`
extra; a tool that uses it only in tests, scripts or examples lists it in `dev`.
The rules are in [local](../standards/verification_and_validation/local.md#mesh-convergence).

**Why.** The maintainer chose it (2026-12-05). On that day the suite held at least
thirteen implementations of the same calculation: one in a tool's library,
eleven near-identical copies in another tool's verification and validation
scripts, and one in a third tool's benchmark. The program's own first release
took the order from a single pair of meshes, which depends on the units of the
result. One tested implementation, checked against the published worked example,
fixes that once and keeps the copies from drifting apart.

**Follows.**

- convergence_verification_program is brought to the tool standard, made public
  and released, then listed in `repos.yml` at layer 1.
- Each tool that carries its own GCI replaces it with the program. A public name
  it removes is deprecated for a release first
  ([G-0009](G-0009-deprecate-before-removing.md)).
- V manual pages for mesh convergence report the quantities the standard lists
  and name the program's tag.
