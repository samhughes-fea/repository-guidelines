# Global verification and validation

The evidence that the tools, chained together, reproduce published designs. It
lives in the orchestrator, because only the orchestrator holds the chain, the
reference designs and the pins. Which checks are global:
[verification and validation](README.md#which-one-a-check-is).

## What it compares against

Each comparison names its [kind of evidence](README.md#kinds-of-evidence).

- **Published studies of reference designs.** The design's own reports and
  papers, held with the design in its database. Each design is judged on its own
  study's basis (its load cases, safety factors, failure criteria and
  allowables), not on one basis imposed on all.
- **Whole-system codes.** An established program that models the whole system
  (an aeroelastic code, a full-structure finite-element model), run on the same
  design for a code-to-code check of the chain.
- **Cross-tool checks.** One tool's result against another's on the same
  design (a beam model against a shell model of the same structure). These
  need two tools, so they are global even when every input is public.

- **Measurements.** Test data for the whole system or a part of it. Only these
  comparisons are called validation.

## How it is kept

- **One script per study, one report.** A study script regenerates every number
  the report quotes; numbers are never typed into the report by hand.
  A report with results from private data is kept in a private repository, even
  when the orchestrator is public
  ([data-and-security](../data-and-security.md#private-data)).
- **Pinned and recorded.** The study runs the tools at their release tags and
  the database at a tag or commit, and writes them, with each external
  program's version, next to the result
  ([repo-types](../repo-types.md#contracts-at-each-boundary)).
- **Reference data screened first.** Before a design's published properties are
  used as a reference, check they agree with that design's own inputs (for
  example, beam properties against its layup). A disagreement is recorded with
  the design, not hidden by the tolerance.
- **Modelled details apart.** A difference that comes from a detail the
  reference did not model is reported beside the comparison, not folded into
  its tolerance.

## When it misses

A global miss is narrowed to one tool and one input and moved into that tool as
a public reproduction ([verification and validation](README.md#rules-that-span-both)).
The orchestrator does not patch a tool's result to match a reference.
