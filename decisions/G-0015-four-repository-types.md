# G-0015. Every repository is one of four types

**Decision.** A repository is a **guideline**, **tool**, **database** or
**orchestrator** repository, as [repo-types](../standards/repo-types.md)
defines them. The type fixes what the repository may hold and what it may depend
on, and maps to one profile in `repos.yml`: tool and orchestrator to
`python-package`, database to `data-repo`; a guideline repository is the source
of the sync and has no profile. A repository states its type at the top of its
`SCOPE.md`.

**Why.** The maintainer asked for the kinds of repository in the suite to be
written down (2026-12-03). The standard knew only two profiles, which say which
files a repository gets but not what belongs in it, so studies, data and shared
standards had no stated home and kept drifting into the tool repositories.

**Follows.** `repo-profile` maps each type to its profile. A repository whose
content fits no type is split, or the maintainer adds a type in a new record.
Builds on [G-0010](G-0010-suite-layering.md) (layering inside the tool type) and
[G-0012](G-0012-link-the-standard-call-shared-workflows.md) (the guideline
repository as the single source).
