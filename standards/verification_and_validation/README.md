# Verification and validation

How a repository shows its numbers are right, where each check lives, and how
it drives the external programs it compares against. Recorded in
[G-0024](../../decisions/G-0024-local-and-global-verification-and-validation.md).

- **Verification:** the code solves its equations correctly.
- **Validation:** the equations describe the real thing well enough, shown by a
  comparison with measurements and by nothing else.

## Kinds of evidence

Every check is one of five kinds. The V manual page, the report and the example
that show it name the kind
([G-0033](../../decisions/G-0033-five-kinds-of-evidence.md)).

| Kind | Compares the result with | Shows | Called |
|---|---|---|---|
| **Equations** | a closed form, a limiting case, a patch test, a symmetry or a conservation law | the right equations are coded | verification |
| **Numerics** | the same model on finer meshes, smaller steps or tighter tolerances | the discretisation and solver error is known and small | verification |
| **Code to code** | another program on the same model | two implementations of the same model agree | verification |
| **Published study** | numbers another author computed for a benchmark or a design | the result agrees with accepted work, whose model may differ | comparison with a published study |
| **Measurement** | measured data, with its uncertainty where it is given | the model describes the real thing | **validation** |

- **Only a comparison with measurements is called validation.** Agreement with
  another calculation, published or not, can share its assumptions and its errors.
- **The kind follows where the number came from, not where it was printed.** A
  measured value quoted in a paper is a measurement; a computed one is a
  published study.

## Two scopes

Any kind of evidence can be local or global. The scope says where a check lives;
the kind says what it proves.

| | Local V&V | Global V&V |
|---|---|---|
| Checks | one tool's own formulation | the tools chained into a whole design |
| Against | closed forms, published benchmarks of that subject, proven codes on the same model, measurements | published studies of reference designs; whole-system codes; measurements |
| Lives in | the tool: its tests and its V manual | the orchestrator: its studies and its report |
| Inputs | public or synthetic | a database's reference designs, which may be private |
| Page | [local](local.md) | [global](global.md) |

The adapters that write, run and read an external program for either scope
follow [external-codes](external-codes.md).

## Which one a check is

Ask in order; the first yes decides.

1. **Does it need more than one tool to produce the number?** Global. It lives
   in the orchestrator, even when each tool already passes its own checks.
2. **Does it need private data, or a whole-design study (loads, safety
   factors, failure criteria across the design)?** Global.
3. **Can it be rebuilt from the tool alone, with public or synthetic inputs and
   at most one external program?** Local. It lives in the tool. This includes one
   tool against a published number of a public reference design (a published
   section stiffness, a published frequency). The design's files stay in the
   reference-design database, their only home; the tool reads them from a
   database checkout when one is present and skips the case otherwise, and never
   commits the numbers it computes from them
   ([G-0026](../../decisions/G-0026-public-reference-designs-can-be-local.md)).

Why: a tool's evidence must travel with the tool, so anyone who installs it can
rerun it; evidence that needs the whole suite or private data can only live where
those are. A public reference design is a published benchmark like any other.

## Rules that span both

- **Local first.** A global check never stands in for a missing local one. A
  new numerical capability lands in a tool with its local evidence before an
  orchestrator relies on it.
- **A global miss is diagnosed down.** When a global result disagrees, the
  orchestrator narrows it to one tool and one input, reproduces it there in
  public terms, and files it in the tool
  ([bugs flow back](../repo-types.md#bugs-flow-back-to-the-tool)). The fix and
  its new local check land in the tool.
- **Never invent a reference value.** A published number is quoted with its
  source, table or figure and units. If it is not published, say so; do not
  estimate, digitise without saying so, or back-calculate one.
- **State the tolerance and why.** Each comparison names its tolerance and the
  reason for it (discretisation error, digitising error, a modelling difference).
  A tolerance is never widened to pass; the cause of the miss is found first.
- **Record what produced each number.** Tool tags, database tag or commit, and
  each external program's name and version, next to the result.
- **Results from private data stay private.** The study's script may be public; the
  numbers, figures and report it computes from private data are kept in a private
  repository ([data-and-security](../data-and-security.md#private-data)).
