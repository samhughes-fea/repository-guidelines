# Loop shape: hypothesise-and-measure

## Purpose

Improve a measurable property (run time, memory, compute cost, a quality metric).
An agent proposes a change and states the effect it predicts; a benchmark measures
it; the measurement, not the agent, decides.

Used by: `compute` (deferred to iteration 2+).

## Trigger

Enqueued by the router when a benchmark regresses past its threshold, when a
`measurement` finding is filed, or on a scheduled sweep of the hot path.

## Pre-step

`graphify(scope=<hot path or module>, max_tokens=<budget>)`. The bundle's
`hot_path` and `recent` fields select what to measure.

## Agent roles

| Role | Does | Tools |
|---|---|---|
| Hypothesiser | States one change and its predicted effect, as a number with a unit. | `graphify`, `read(file_in_bundle)` |
| Implementer | Makes the change on a branch. | `graphify`, `read(file_in_bundle)`, write within the scope |

## Adjudication

A benchmark run on the base and on the branch, same machine class, repeated enough
to bound noise. The finding carries `evidence.measurement` (`metric`, `value`,
`baseline`, `threshold`). A change that does not beat the baseline by more than the
noise bound is closed as `rejected_as_noise`, whatever the agent claims.

## Output contract

- A finding with `measurement` evidence and `proposed_resolution: benchmark_add` or
  `code_fix`.
- A pull request only when the measurement confirms the prediction.

## Failure modes

| Failure | Response |
|---|---|
| No benchmark covers the scope | File `benchmark_add`; do not change code |
| Effect within noise | `rejected_as_noise` |
| Prediction wrong in sign | Record in the scorecard against the prompt version |
| Change breaks correctness | Routed through `gate-and-route`; the change is dropped |
