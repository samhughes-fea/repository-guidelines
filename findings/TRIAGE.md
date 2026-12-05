# Triage of this repository's own findings

The documentation detectors run on this repository under
[`.docs-policy.yml`](../.docs-policy.yml): the Python in `scripts/` against the
docs in `conventions/documentation/` and `machinery/documentation/`. Every
finding they file is recorded here and carries its disposition in its JSON.
[self-check](../.github/workflows/self-check.yml) fails on a finding this store
does not record.

The first run (Phase 7) filed eleven findings, and fixing two of them filed a
twelfth. Three were real and are resolved; five are noise; four are deferred.

| Finding | Class | Module | Disposition | Why |
|---|---|---|---|---|
| doc-0001 | `doc_stale` | `conventions/documentation/layout.md` | rejected as noise | xref read `hierarchy_conformance()` and `orphans()` in prose as Python symbols. They are the graph package's JavaScript query functions, which the Python graph cannot hold. xref is language-blind (BACKLOG.md). |
| doc-0002 | `doc_stale` | `conventions/documentation/worked-example/triage-log.md` | rejected as noise | The same two names, the same cause. |
| doc-0003 | `opaque_name` | `scripts/audit.py` | rejected as noise | `main` is the entry-point convention for a script run with `python scripts/<name>.py`; its meaning is the module's. The naming detector should exempt it (BACKLOG.md). |
| doc-0004 | `summary_unavailable` | `scripts/check_links.py` | **accepted, resolved** | Nothing called `check_links.main`, so its summary could only be inferred. `tests/test_check_links.py` now calls it, the summary is `derived`, and the detector no longer files it. |
| doc-0005 | `opaque_name` | `scripts/render.py` | rejected as noise | `main`, as doc-0003. |
| doc-0006 | `opaque_name` | `scripts/audit.py` | deferred | Two path segments where the policy asks for three. `scripts/` is the flat folder of the sync platform's scripts, which predates the framework; regrouping it waits until the platform is retired or moved (BACKLOG.md). |
| doc-0007 | `opaque_name` | `scripts/check_links.py` | deferred | As doc-0006. |
| doc-0008 | `opaque_name` | `scripts/render.py` | deferred | As doc-0006. |
| doc-0009 | `opaque_name` | `scripts/targets.py` | deferred | As doc-0006. |
| doc-0010 | `test_mirror_missing` | `scripts/check_links.py` | **accepted, resolved** | There was no test. `tests/test_check_links.py` adds three. |
| doc-0011 | `test_mirror_missing` | `scripts/targets.py` | **accepted, resolved** | There was no test. `tests/test_targets.py` adds three. |
| doc-0012 | `opaque_name` | `scripts/check_links.py` | rejected as noise | Filed once doc-0004 was fixed: with a caller, `check_links.main` reaches `derived` and the naming detector sees `main`. As doc-0003. |
| doc-0013 | `opaque_name` | `scripts/local_result.py` | rejected as noise | `main`, as doc-0003. The script's other vague names (`git`, `get_ok`, `run`) were renamed before it merged, so they filed nothing. |
| doc-0014 | `opaque_name` | `scripts/local_result.py` | deferred | As doc-0006. |

A resolved finding names `detector:naming@0.4.0` as its resolver: the detector
that filed it ran again after the fix and filed nothing. The disposition is a
human's call recorded in the finding; the resolution is the mechanism's
(rule 6).

## Adding a finding

```bash
node machinery/documentation/bin/cli.js detect . --policy .docs-policy.yml --store findings
```

Set the new finding's `disposition` (and `status`), add a row above, and commit
both with the change that caused it.
