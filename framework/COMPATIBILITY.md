# Compatibility

How the contracts in `schemas/` change without breaking the machinery and the
consumers that depend on them. `devloop-contracts check-compat` and rule 1's check
enforce it; [tests/compat.test.js](tests/compat.test.js) proves the enforcement.

## Additive-only

A published schema file (`schemas/<kind>/v<N>.json` as it stands at a
`contracts-v*` tag) changes only additively:

- A new field is **optional and carries a `default`**.
- A new enum value may be added; none may be removed.
- Bounds may loosen, never tighten. A type may widen, never narrow.
- Every additive change raises the file's `x-schema-version` minor (`1.0.0` to
  `1.1.0`).

Anything else is breaking: removing or renaming a field, making a field required,
removing an enum value, narrowing a type, tightening a bound, changing a
pattern or format, closing an object, changing a conditional (`if`/`then`/`allOf`),
or changing `$id`. The check is structural and conservative: a change it cannot
prove safe counts as breaking.

A breaking change goes in a **new file**, `schemas/<kind>/v<N+1>.json`, with
`x-schema-version` `<N+1>.0.0`. The old file stays, unchanged, through its
deprecation window. A published file is never mutated in place and never deleted
inside its window.

## N and N−1

A document names the schema it was written against in `schema_version`
(`<major>.<minor>.<patch>`). A validator accepts:

- the latest major present (N) and the one before it (N−1);
- within a major, any minor up to the file's own `x-schema-version` minor.

It rejects every other version as unknown, including a newer minor than it knows
(it cannot validate fields it has never seen). A document with no
`schema_version` is rejected outright.

## Deprecation timeline

| When | What |
|---|---|
| `contracts-vX` ships `v<N+1>.json` | Both majors validate. Machinery starts emitting N+1. CHANGELOG names the breaking changes and the migration. |
| One manifest release later | The manifest pins machinery that emits only N+1. Consumers still holding N documents get them validated as N−1. |
| Two manifest releases later, at the earliest | `v<N−1>.json` may leave the accepted set (it is kept in git history). The release notes say so one release ahead. |

The window is counted in manifest releases, not days, because consumers move by
manifest ([rule 4](../START_HERE.md)).

## Migration procedure

1. Write `v<N+1>.json` beside `v<N>.json`, and a migration note in the contracts
   CHANGELOG listing each breaking change and the rewrite it needs.
2. Add example documents for N+1 under `tests/fixtures/valid/<kind>/`, and keep the
   N examples: both must validate.
3. Ship a `contracts-v*` minor (pre-1.0) or major release.
4. Update each machinery package to emit N+1 within the same manifest release,
   still accepting N on input.
5. Consumers re-validate their stores with
   `devloop-contracts validate --kind <kind> <store>`; documents still on N pass as
   N−1 until the window closes.
