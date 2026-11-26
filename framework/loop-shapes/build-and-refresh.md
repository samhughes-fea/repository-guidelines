# Loop shape: build-and-refresh

## Purpose

Keep a derived artefact current with its source: the code graph, recorded bundles,
generated consumer files. It rebuilds, compares, and proposes the refresh.

Used by: `graph` (Phase 3, `regenerate_graph`), the generator's `sync-manifest`
(Phase 6).

## Trigger

A push to the default branch that changes extracted files; a new manifest release;
a finding with `proposed_resolution: regenerate_graph`.

## Pre-step

`graphify(scope=<changed paths>, max_tokens=<budget>)` on the stored graph, to know
what the refresh should touch, before any extraction runs.

## Agent roles

None needed: extraction and generation are deterministic. An agent may draft the
pull request description.

## Adjudication

Determinism: the same source and the same tool version produce byte-identical
output. A refresh is proposed only when the rebuilt artefact differs from the
stored one, and the diff is the evidence (`artifact_ref`).

## Output contract

- A pull request with the refreshed artefact and its diff; never a direct push to a
  default branch.
- `GENERATED.md` updated with the tool version when the artefact is generated files.

## Failure modes

| Failure | Response |
|---|---|
| Output not reproducible | A finding against the extractor; the refresh is not proposed |
| Consumer edited a generated region | Generator refuses to overwrite; files a finding |
| Refresh re-triggers itself | Router cycle check (the refresh's own commit changes no extracted file) |
