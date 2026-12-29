# Testing

## Layout

- `tests/` mirrors `src/<package>/`: `tests/<subpackage>/test_<module>.py`.
- Shared fixtures live in `conftest.py` at the lowest level that needs them.
- `pytest -q` from the repository root runs everything that needs no private data
  and no optional system tool.

## Markers

| Marker | Means | CI |
|---|---|---|
| `slow` | over about 5 s | skipped on PRs, run on `main` and nightly ([fast lane](ci.md#pull-request-fast-lane)) |
| `private_data` | needs a checkout of a private database repository | skipped when absent |
| `external` | needs a system tool (gmsh, ccx) | skipped when absent |

Markers are registered in `pyproject.toml` (`--strict-markers`).

## What every change carries

- A bug fix carries a test that fails before the fix and passes after, named after
  the defect where there is a bug log ID.
- A new public name carries a test of its documented behaviour and limits.
- A numerical result carries a check against a closed form, a limiting case or a
  published value, with the tolerance stated; it is listed in the V manual
  ([documentation](documentation.md)).

## Golden numbers

Golden files (`tests/golden/*.json`) hold reference results and the public-API
snapshot.

- A refactor leaves the files unchanged, and the numbers it computes still match them
  to [round-off](#round-off).
- A deliberate change regenerates them with the repository's snapshot command, in
  the same pull request, with the `golden-change` label and the reason in the
  changelog.
- Golden files never hold private inputs or results computed from private inputs.

## Round-off

A change is round-off when both hold:

- mesh nodes move by less than 0.01 mm, the default for blade-sized meshes; a tool
  whose meshes are smaller may state a limit relative to the mesh size in its
  `CONTRIBUTING.md` instead;
- every stored number (a golden file, a recorded reference, a value in a test) still
  passes within the tolerance it already has.

Leave the stored numbers as they are for such a change: storing each small shift
would let them drift past the tolerance unseen. Anything larger is a change of
result: `golden-change`, and the maintainer's yes
([merging](pull-requests.md#merging)).

## Examples

Numbered examples are executable documentation. `examples/run_all.py` runs every
example script, and CI runs it on each pull request (`examples` job). An example
that needs private data or a system tool skips with a message.

In the [fast lane](ci.md#pull-request-fast-lane) CI sets `EXAMPLES_LANE=fast`, and
`run_all.py` may leave out the examples it lists as slow (over about a minute
each); `main`, the nightly run and `full-ci` set `full` and run them all. Why: a
few full-size examples (whole blades, convergence studies) take most of an hour,
which a pull request should not wait for.

When the examples a pull request must run near the job's 30-minute limit, split
them rather than raise it: set `tests.examples-shards` in `repos.yml` and CI runs
the examples job that many times in parallel, with `EXAMPLES_SHARD` (from 1) and
`EXAMPLES_SHARDS` set. `run_all.py` then runs only its share, so every example
still runs once; it splits by a rough run time per example so the shards finish
together. Set `examples-shards` only once `run_all.py` reads `EXAMPLES_SHARD`:
until then CI runs every example in the first shard. Why: the limit catches a hung
example, and a longer one would only let slow runs wait longer.

## Private data

The only private data a tool's test reads is a published design's, from a local
checkout ([data-and-security](data-and-security.md#private-data)). It finds
the checkout through `PRIVATE_DATA_DIR` or a git-ignored `private_data/` at the
repository root, and skips cleanly when it is absent. Public CI never has it.

A repository that still uses an older, data-set-specific variable, marker or
folder name renames it to these in its next minor release, reading the old
variable as a fallback with a `DeprecationWarning` for one release
([api-stability](api-stability.md)).

## Consumers

A repository lower in the stack may run its consumers' test suites against its
own checkout (a `consumers` job), so a breaking change is caught before release.
That job pins each consumer's `main`.

## Coverage

Coverage is measured on full runs, on one Python version, and reported in the job summary. There
is no fixed threshold; a pull request should not lower coverage of the code it
touches.
