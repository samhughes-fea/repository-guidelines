# G-0017. Dependencies between repository types point one way, through fixed contracts

**Decision.** Orchestrators depend on tools and databases; tools depend on lower
tools; every repository depends on the guideline repository. Nothing depends on
an orchestrator, and a database or guideline repository depends on nothing in
the suite. Each boundary passes only a fixed, versioned contract: the standard
and shared workflows (synced files and a pinned commit), a tool's public API (a
release tag), or a database's documented format (its schema version, and a tag
or commit). A database owns its format and a tool owns its API; mapping one onto
the other is the orchestrator's job. An orchestrator records the versions it
used next to each result. The table in
[repo-types](../standards/repo-types.md#contracts-at-each-boundary) is the
contract.

**Why.** One-way dependencies let each repository be tested, released and kept
private or public on its own. Keeping data formats out of tools stops a private
layout leaking into a public library, and recording versions makes a result
reproducible.

**Follows.** A tool's `src/` never reads a database layout; its tests and
examples may read a database checkout and skip without it
([data-and-security](../standards/data-and-security.md#private-data)). A bug or gap an
orchestrator finds is filed in the tool or database with a public reproduction;
the orchestrator works around it on its pinned tag until a fixed release lands. Tools
release bottom up, then orchestrators move their pins. Extends
[G-0010](G-0010-suite-layering.md) from the tool layers to all four types.

Superseded in part by [G-0032](G-0032-results-from-private-data-stay-private.md) (which designs a tool's tests may read).
