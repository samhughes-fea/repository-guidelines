# G-0026. A single-tool check on a public reference design is local

**Decision.** Amends the second question of
[G-0024](G-0024-local-and-global-verification-and-validation.md)'s rule for
which check is which. A check that needs one tool and at most one external
program, and compares with a published number of a public reference design (a
section stiffness, a frequency, a deflection), is local and stays in the tool.
The design's files stay in the reference-design database, the only home of
reference design data: the tool reads them from a database checkout found by the
lookup the database's own rules define (its environment variable, then its
folder in the consumer's root), skips the case when there is none, and never copies the
files into its tree or fetches them from another source. A check that needs
private data, several tools, or a whole-design study stays global.

**Why.** The maintainer chose it (2026-12-05), and ruled the same day that
reference design data lives only in the database. A published table of a public
reference design is a published benchmark like any paper's, and keeping such
cases lets a tool's manual show its method on a real blade. Reading from the
database rather than a copy or an upstream URL keeps one home for the data, so
every tool and the orchestrator check against the same file.

**Follows.** [verification and validation](../standards/verification_and_validation/README.md#which-one-a-check-is)
and [local](../standards/verification_and_validation/local.md#where-it-lives)
own the rule. Such a case is opt-in: it is skipped without a checkout and
compares with the published numbers at run time. The numbers it computes from
the database's files (results, golden values, report tables, figures) are never
committed (maintainer, 2026-12-09): the code is public, the results stay
private.
