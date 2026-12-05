# G-0022. The layer order lives in `repos.yml`

**Supersedes** [G-0010](G-0010-suite-layering.md).

**Decision.** The tool repositories are layered and imports point down only, as
before. The order is no longer written in a decision record: each tool's `layer`
in `repos.yml` is the one home of its place in the suite. A repository imports
only repositories in lower layers. Two repositories may share a layer when
neither imports the other. A tool that feeds others through a protocol they
define sits below them, so they can import its types later without a move.

With plybook, bem and rotor-dynamics added, the order is:

| Layer | Tools |
|---|---|
| 1 | implicit-geometry-kernel, bem |
| 2 | laminate-constitutive-model |
| 3 | plybook |
| 4 | shell-fem |
| 5 | anisotropic-section-model (shell-fem in tests only) |
| 6 | 1d-fem |
| 7 | rotor-dynamics |

This table records the order on the day; `repos.yml` wins where they differ.

**Why.** G-0010 named five repositories in order, so every new tool would have
needed a new record, and the record and `repos.yml` could disagree. plybook
imports laminate-constitutive-model and produces the laminates that shell-fem,
anisotropic-section-model and 1d-fem take, so it belongs between them, which
the old numbering had no room for. bem imports no sibling. rotor-dynamics
assembles blade modes from 1d-fem and loads from bem, so it sits on top.

**Follows.** [architecture](../standards/architecture.md#across-the-suite); the
render tests check that every sibling a repository installs in CI sits in a
lower layer. Releases go from the bottom up. Moving a tool is a pull request to
`repos.yml`.
