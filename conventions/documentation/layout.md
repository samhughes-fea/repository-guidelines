# Layout: the tree is a claim

Every directory asserts a boundary: "these modules belong together, and the name says
why". An agent reads the tree before it reads any code, and a bundle carries the tree
as `layout.children` with each directory's `summary_source`. A tree that keeps its
claims lets an agent skip whole subtrees. A tree that does not keep them is worse
than no tree. Findings: `decorative_hierarchy`, `boundary_leak`, `flat_namespace`,
`orphan_directory`, `directory_cohesion`, `imbalanced_fanout`, `over_partitioning`,
`deep_nesting` ([taxonomy.md](taxonomy.md#layout)).

## Decorative hierarchy is safety-critical

An agent given a bundle with a clean-looking tree trusts it. If
`src/billing/invoices/` holds a currency converter and an audit logger, an agent asked
about invoices will skip them, or worse, describe them as part of invoicing. A lying
tree does not produce missing findings; it produces **confidently wrong** ones, with
graph evidence that looks authoritative.

So: **fix or annotate the tree before trusting its summaries.**

- The summary classifier only gives a directory `name_only` when its name is
  descriptive and its modules form one connected component of dependencies. A
  descriptive name over unrelated modules gets `derived` (its contents, not its name)
  and a bucket name over unrelated modules gets `inferred`.
- When a bundle shows a directory below `name_only`, a judge does not use its name as
  evidence, and it reads the directory's modules as unrelated until shown otherwise.
- If the tree cannot be fixed in the same change, annotate it: a docstring in the
  directory's `__init__.py` that says what is actually there. The classifier then
  reports `docstring`, which is true, instead of a name that is not.

## Rules

1. **Every directory asserts a boundary.** Its modules depend on one another or share
   a reason to change. Measured two ways: dependency components (one, for
   `name_only`) and co-change `cohesion` over history (policy threshold, default 0.2;
   commits touching more than 10 files are ignored).
2. **Depth 3 to 5.** A module sits 3 to 5 directories below the repository root
   (`src/ledger/rates/fx.py` is 3). Shallower means a flat namespace; deeper means
   `deep_nesting`. Small packages may be shallower; they are not flagged for it.
   A repository whose own rules set a tighter limit writes it as `layout.depth_max`
   in its policy.
3. **Fanout 3 to 15.** A directory has 3 to 15 children (modules and directories).
   Fewer, and the level adds a step without a boundary (`over_partitioning` when
   chained); more, and the directory is a list, not a grouping
   (`imbalanced_fanout`). A directory that is one cohesive module family may have
   fewer; that is a triage call, recorded as `rejected_as_noise` with the reason.
4. **The public surface is declared.** In Python, a package's `__init__.py` imports
   what the package offers, and its docstring says what the package is; in
   TypeScript, `index.ts` does both. Anything not reachable from it is private to the
   package, and reaching it from outside is a `boundary_leak`.
5. **No private reach-through.** A module does not import an underscore name from
   another module, sibling or not. If two modules need the same helper, the helper is
   public in a module named for it (see the worked example's fix 03).
6. **No empty directories.** A directory with no module, or only modules nothing
   imports, is an `orphan_directory`.

## How the rules are checked

All by detectors, over the graph (rule 5):

| Rule | Query |
|---|---|
| 1 | `graphify` layout `summary_source`; `cohesion(dir)` |
| 2 | node `file` depth |
| 3 | `contains` edges per directory |
| 4, 5 | `hierarchy_conformance()` with `leak: true` |
| 6 | `orphans()` |

The thresholds above are defaults. A repository's policy (`.docs-policy.yml`,
Phase 7) may change them, and the change is visible in its findings' evidence.
