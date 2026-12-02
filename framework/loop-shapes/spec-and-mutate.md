# Loop shape: spec-and-mutate

## Purpose

Make tests prove what they claim. An agent writes or strengthens a specification
(tests) for a module; a mutation run checks that the tests fail when the code is
wrong.

Used by: `testing` (deferred to iteration 2+).

## Trigger

Enqueued by the router when coverage of a public symbol drops, when a mutant
survives in a scheduled mutation run, or when a `code_bug` finding is accepted
(the fix needs a test that would have caught it).

## Pre-step

`graphify(scope=<module>, max_tokens=<budget>)`. The bundle's `tests` field lists
which tests cover which symbols; the agent reads only those and the module.

## Agent roles

| Role | Does | Tools |
|---|---|---|
| Specifier | Writes tests for the symbols the bundle lists as uncovered or weakly covered. | `graphify`, `read(file_in_bundle)`, write under the test mirror |

## Adjudication

A mutation tool run over the scope. Each surviving mutant is
`evidence.mutation_evidence` (`mutant_id`, `operator`, `survived: true`,
`tests_run`). A new test is kept only if it kills at least one mutant that survived
before it. The scorecard's `mutation_escape_rate` measures the loop.

## Output contract

- Findings with `mutation_evidence`, `proposed_resolution: test_fix`.
- A pull request adding tests, with the before and after survivor counts.

## Failure modes

| Failure | Response |
|---|---|
| Test asserts the implementation, not the contract | Kills no new mutant; dropped |
| Equivalent mutants inflate the escape rate | Mark the mutant equivalent in the finding; `rejected_as_noise` |
| Mutation run exceeds the CI budget | Narrow the scope through graphify; never sample silently |
