# Conventions

What a consuming repository is asked to do, one folder per domain. Each convention
says what its rules are, why, and which findings break them; the machinery that
checks them lives in `machinery/<domain>/`, and the finding format in
`framework/schemas/finding/`.

| Domain | Version | Spec | Worked example |
|---|---|---|---|
| documentation | `doc-v*` tags, [CHANGELOG](documentation/CHANGELOG.md) | [documentation/spec.md](documentation/spec.md) | [documentation/worked-example/](documentation/worked-example/) (Python) |

Each convention folder holds `spec.md`, `rationale.md`, `taxonomy.md`, its
sub-conventions, a `worked-example/` and a `CHANGELOG.md`. A convention is versioned
on its own (rule 12).

Deferred to iteration 2 or later: `solid`, `compute`, `commits`, `testing`,
`security`. See [ROADMAP.md](../ROADMAP.md) and [BACKLOG.md](../BACKLOG.md).
