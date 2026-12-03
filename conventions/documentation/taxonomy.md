# Finding taxonomy

The documentation domain's finding classes (`subclass` in `finding/v1.json`), what
files each, the evidence it must carry, and its default resolution. Every finding also
carries the fields `finding/v1.json` requires of all findings and `context_acquired`
([spec.md](spec.md#5-evidence-context_acquired)); a judge finding also carries `agent`.

"Detector" means one of the deterministic detectors in `machinery/documentation/detectors/`
(coverage, xref, naming, layout), built on graph queries (rule 5). "Judge" means the
doc-auditor, called only after the detectors, and only on a bundle. Which mechanism
files each class is in `machinery/documentation/registry.json`.

## Content

| Class | Means | Filed by | Required evidence | Default resolution |
|---|---|---|---|---|
| `doc_stale` | a public symbol has no doc entry, or its entry says something the code no longer does | detector (coverage, `unmapped`) for a missing entry; detector (xref) for a backticked name that resolves to nothing; judge for a wrong one | `graph_evidence` of the query, or for a wrong entry the doc file and line plus a `measurement` or failing test showing the code's behaviour | `doc_fix` |
| `code_bug` | the code does not do what its name, signature, doc or test says | judge or a test | `measurement` (value against baseline) or `mutation_evidence`, and an `artifact_ref` to how it was reproduced | `code_fix` |
| `structural_ambiguity` | no single plain sentence explains what the scope does; the architectural smell report | judge | `attempted_explanation` and `why_it_failed` (the schema enforces both), plus `graph_evidence` of the structure that forced the exception | `design_note`, then usually `code_fix` |

## Retrieval

| Class | Means | Filed by | Required evidence | Default resolution |
|---|---|---|---|---|
| `context_bloat` | the scope's bundle is over budget at its smallest, and nothing in the scope's job justifies the size | detector (`budget_used > budget_max` at the last shedding level) | `measurement` with `metric: budget_used`, `value`, `threshold` (the budget); `context_acquired` of that bundle | `code_fix` (split), or `rejected_as_noise` with a written justification |
| `context_fragmentation` | understanding the scope needs more files than the budget allows: its behaviour is spread over many modules | detector (count of distinct files in `inbound`, `outbound` and `symbols` against the policy's limit) | `measurement` of that file count with `threshold`; `graph_evidence` listing the files | `code_fix` (gather the responsibility into one place) |

## Naming

See [naming.md](naming.md) for the rules these enforce.

| Class | Means | Filed by | Required evidence | Default resolution |
|---|---|---|---|---|
| `opaque_name` | a node's name does not say what it is, so its summary is `docstring` or `derived` instead of `name_only`; or a module path has fewer segments than the policy's minimum. Not filed for a bucket name (that is `generic_bucket`) or an `inferred` node (`summary_unavailable`) | detector (naming) | `graph_evidence` with the node's `summary_source` and the token that failed (banned bucket, vague word, too short) | `code_fix` (rename) |
| `generic_bucket` | a module or directory is named only with banned or vague words (`utils`, `misc`, `helpers`); or a file holds more than 10 public top-level symbols in 3 or more unrelated groups | detector (naming) | `graph_evidence` with the name and the banned segment, or the symbol and group counts | `code_fix` (rename or split) |
| `name_content_mismatch` | the name or path is descriptive but describes something else than the contents do. Detected where it shows in imports: a module in a descriptively named directory that shares no dependency with its siblings and all of its dependencies with one other directory | detector (naming, import-vs-path) | `graph_evidence` with the directory, the directory it depends on, and the modules | `code_fix` (move) |
| `summary_unavailable` | nothing deterministic explains the node: it is weaker than the policy's `summary_source.minimum` (default: it is `inferred`) | detector (naming) | `graph_evidence` with `summary_source: inferred` | `code_fix` (rename, annotate, or document) |
| `test_mirror_missing` | a module with public code has no test file at the mirrored path (`src/ledger/export.py` → `tests/ledger/test_export.py`) | detector (naming) | `graph_evidence` with the expected path | `test_fix` |

## Layout

See [layout.md](layout.md) for the rules these enforce.

| Class | Means | Filed by | Required evidence | Default resolution |
|---|---|---|---|---|
| `decorative_hierarchy` | a directory's descriptive name claims a boundary its modules do not keep: they fall into more than one dependency component | detector (layout) | `graph_evidence` of the component count and the cohesion score | `code_fix` (move), or an annotation in the directory's `__init__` docstring until then |
| `boundary_leak` | a module reaches a private symbol of another module | detector (`hierarchy_conformance`, `leak: true`) | `graph_evidence` with `from`, `to` and `symbol` | `code_fix` (make it public on purpose, or move the caller) |
| `flat_namespace` | a directory of 3 or more units holds them side by side unrelated: as many dependency components as units | detector (layout) | `graph_evidence` with file and component counts | `code_fix` (split by what the modules do) |
| `orphan_directory` | a directory holds no module, or only modules nothing imports | detector (`orphans`) | `graph_evidence` of the query result | `code_fix` (remove or wire in) |
| `directory_cohesion` | a directory's units rarely change together (co-change cohesion below the policy's threshold) | detector (`cohesion`) | `graph_evidence` with the score, the pairs and the commit window | `design_note` (history can be wrong; read before moving) |
| `imbalanced_fanout` | a directory has fewer than 3 or more than 15 children | detector (layout) | `graph_evidence` with the child count | `code_fix` |
| `over_partitioning` | directories that hold one module each, chained or side by side, so the tree adds steps without adding boundaries | detector (layout) | `graph_evidence` listing the single-module directories | `code_fix` (flatten) |
| `deep_nesting` | a module more than `layout.depth_max` (5) directories below the repository root | detector (layout) | `graph_evidence` with the path and depth | `code_fix` |
| `circular_dependency` | modules import one another in a cycle | detector (layout, `cycles`) | `graph_evidence` with the cycle, and `proposed_break_point`: the edge into the member the rest of the cycle depends on least | `code_fix` (cut that edge) |

## Rules for every class

- A detector finding is authoritative because its query is. A judge finding is filed
  on deterministic evidence plus the judge's reasoning, never on the reasoning alone
  (rules 6 and 7).
- `cross_refs` links findings that share a cause. The worked example's three
  reconcile findings are one design problem seen three ways; triage resolves them
  together.
- One directory can be two findings. `misc/` in the worked example is a
  `generic_bucket` (its name; naming detector) and a `flat_namespace` (its contents;
  layout detector). They are filed separately because the fixes differ, a rename
  and a split, and triage links them with `cross_refs`.
- A class not in this file is not filed. A judge that wants a new class proposes it
  in `BACKLOG.md`.
