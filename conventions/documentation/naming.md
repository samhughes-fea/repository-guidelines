# Naming

Names are the cheapest documentation an agent gets: a `name_only` node costs its name
and signature in a bundle and nothing more. These rules keep as many nodes there as
possible. Findings: `opaque_name`, `generic_bucket`, `name_content_mismatch`, `test_mirror_missing`,
`summary_unavailable` ([taxonomy.md](taxonomy.md#naming)).

## The contract

**A graph node's summary must be derivable from its name and type signature alone.**

That is what `summary_source: name_only` means, and it is the target for every
public node. The classes, strongest first, as `machinery/graph/graphify/summary.js`
assigns them:

| Class | When | Cost in a bundle |
|---|---|---|
| `name_only` | the name is descriptive, and for a function the signature is fully annotated | name and signature |
| `docstring` | the name is not enough but a docstring is | plus one line |
| `derived` | neither, but the neighbourhood is: a module's members, a function's callees and callers, a directory's connected children | plus one line built from other names |
| `inferred` | nothing deterministic explains it | flagged `authoritative: false`, no summary |

A node below `name_only` is not wrong by itself; a docstring is a fine explanation. It
becomes a finding when the reason is the name:

- `summary_unavailable` when a node is `inferred`. Nothing a judge says about it can
  be checked.
- `opaque_name` when the name fails the rules below and the node is not `name_only`.
- `generic_bucket` when the name is made only of banned or vague words.

## Rules

1. **Path segments are meaningful.** Every directory and module name has at least one
   word of 3 or more letters that is not banned or vague. A single-word name has at
   least 4 letters. `fx` fails; `rates/fx.py` passes because the directory carries it.
2. **No banned buckets.** `utils`, `helpers`, `common`, `misc`, `core`, `base`,
   `shared`, `lib`, `types` are banned as a whole name. Qualified, they are allowed:
   `money_utils` names what the utilities are for. The list is
   `BANNED_BUCKETS` in the summary classifier, and a policy may extend it.
3. **Vague words do not count.** `data`, `info`, `manager`, `handler`, `process`,
   `do`, `run`, `item`, `thing` and the rest of `VAGUE` name an activity or a container
   without saying which. A name made of them only is a bucket.
4. **A file is named for its primary symbol.** A module exists for one public class or
   one family of functions, and its name says which. If you cannot name the file
   without "and", it is two files.
5. **Functions are annotated.** A function reaches `name_only` only with every
   parameter and its return annotated. The signature is half the contract.
6. **Tests mirror the tree.** `src/ledger/reconcile.py` is tested in
   `tests/ledger/test_reconcile.py`. The extractor finds tests by their imports, but
   a human finds them by path, and a missing mirror is the first sign of an untested
   module. A module with public code and no mirrored test is `test_mirror_missing`.

## What the rules cannot see

A descriptive name that describes the wrong thing passes every rule above. One case
shows in the imports, and the naming detector files it as `name_content_mismatch`:
a module in a descriptively named directory that shares nothing with its siblings
and everything with one other directory. Other cases, a well-named function that does
something else, show only to a reader; the doc-auditor files them as `doc_stale` or
`code_bug`, with a measurement. The rules make names checkable; they do not make
them true.
