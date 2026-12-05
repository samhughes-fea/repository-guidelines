# G-0026. A single-tool check on a public reference design is local

**Decision.** Amends the second question of
[G-0024](G-0024-local-and-global-verification-and-validation.md)'s rule for
which check is which. A check that needs one tool and at most one external
program, and compares with a published number of a public reference design (a
section stiffness, a frequency, a deflection), is local and stays in the tool,
provided the tool reads the design from its public source: the published
definition file, pinned by URL and version, under a licence that allows it. A
check that reads a database record or any private data, needs several tools, or
is a whole-design study stays global.

**Why.** The maintainer chose it (2026-12-05). A published table of a public
reference design is a published benchmark like any paper's, and keeping such
cases lets a tool's manual show its method on a real blade. The first wording
would have moved every reference-blade case out of the tools, emptying their
manuals of blade examples without making any check more reproducible.

**Follows.** [verification and validation](../standards/verification_and_validation/README.md#which-one-a-check-is)
and [local](../standards/verification_and_validation/local.md#where-it-lives)
own the rule. A tool example that today reads a public reference design from a
database checkout either switches to the public source or moves to the
orchestrator.
