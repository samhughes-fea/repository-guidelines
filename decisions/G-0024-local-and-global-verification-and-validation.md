# G-0024. Verification and validation is local in tools and global in orchestrators; one adapter per external program

**Decision.** Every check that a number is right is either local or global
([verification and validation](../standards/verification_and_validation/README.md)).
A local check exercises one tool's formulation against closed forms, published
benchmarks or a proven external program on the same model; it lives in the tool,
with public or synthetic inputs, as a test and a V manual page. A global check
chains tools on a reference design against its published study, a whole-system
code or another tool; it lives in the orchestrator. The adapter that writes,
runs and reads an external program has one owner: the tool whose local checks
use it. An orchestrator imports that adapter and owns only adapters for programs
no single tool needs. Licensed programs are never committed or redistributed,
and no repository holds third-party programs; results from our own runs may be
published where the terms allow.

**Why.** The maintainer chose it (2026-12-04). A tool's evidence must be
rerunnable by anyone who installs the tool, so it cannot depend on the suite or
on private designs; evidence that needs the whole chain or private references can
only live in the orchestrator. Keeping each adapter beside the formulation it
checks gives it one home to fix and stops two copies drifting apart, which had
started to happen when an orchestrator and a tool each carried drivers for the
same solvers.

**Follows.**

- The standard's pages own the rules:
  [local](../standards/verification_and_validation/local.md),
  [global](../standards/verification_and_validation/global.md) and
  [external-codes](../standards/verification_and_validation/external-codes.md).
- [repo-types](../standards/repo-types.md) lets a tool hold optional adapters
  for the external programs its local checks use, narrows an orchestrator's
  drivers to programs no single tool needs, and adds the tool -> external
  program contract.
- A tool that holds a program's recorded output numbers keeps them with their
  provenance and regenerates them with its own script.
- An orchestrator that carries a copy of a tool's adapter replaces it with an
  import of the tool's adapter, deprecating any public name it removes
  ([G-0009](G-0009-deprecate-before-removing.md)).

Superseded in part by [G-0026](G-0026-public-reference-designs-can-be-local.md) (the second question of the rule).
