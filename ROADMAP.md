# Roadmap

The order of work. A phase starts only when the one before it is merged; the brief is
[START_HERE.md](START_HERE.md).

## Iteration 1 (target tag `v0.1.0`)

| Phase | Builds | Tag | State |
|---|---|---|---|
| 1. Charter and contracts | README, CHARTER, ROADMAP, BACKLOG, `framework/` (5 schemas, 6 loop shapes, validators, CLI, rule checks) | `contracts-v0.1.0` | Done (#5) |
| 2. Manifest and compat CI | `manifest/`, `manifest-compat.yml` | none | Done (#6) |
| 3. Graph substrate | `machinery/graph/`: extractors, `graphify`, queries, action | `graph-v0.1.0` | Done (#8) |
| 4. Documentation convention | `conventions/INDEX.md`, `conventions/documentation/` with the worked example | `doc-v0.1.0` | Done (#10) |
| 5. Documentation machinery | `machinery/INDEX.md`, `machinery/documentation/`: detectors, judges, emit-finding | `doc-v0.2.0` | Done (#13) |
| 6. Generator and adopters | `generator/`, `adopters/`, `examples/worked-example-index.md` | none | Done (#14) |
| 7. Dogfood and success | the remaining workflows (`release.yml` shipped early, in Phase 2), `.docs-policy.yml`, `findings/`, agents, CODEOWNERS, PR template, `RETROSPECTIVE.md` | `v0.1.0` | In review |

Go/no-go: success criteria 5 and 6 (a rename shrinks `budget_used`; a directory move
upgrades `summary_source` from `inferred` to `name_only`). If either fails, iteration 1
stops and the graph substrate is reworked before anything else.

## Iteration 2

Input: the iteration 1 [RETROSPECTIVE.md](RETROSPECTIVE.md). Expected, not committed:

- The next domain from the deferred list, chosen by the retrospective, not by appetite.
- GitHub API integration in the generator.
- Whatever reordering the retrospective asks for.

## Iteration N+1

New domains only under the stop rule in [CHARTER.md](CHARTER.md). Until all four of
its conditions hold, iterations deepen the existing domains instead of adding new ones.
