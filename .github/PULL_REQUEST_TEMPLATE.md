<!-- Title: a Conventional Commit, e.g. feat(documentation): ... (AGENTS.md). -->

## What changes

<!-- One paragraph: what this changes and why. Link the phase or decision. -->

## Labels

One type (a check asks for it) and the areas it touches ([labels](../standards/labels.md)).

## Checks

- [ ] `npm ci && npm test --workspaces`
- [ ] `node framework/src/cli.js check-repo . --require-own-finding`
- [ ] `node framework/src/cli.js check-manifest`
- [ ] `python -m pytest -q` and `python scripts/check_links.py`
- [ ] A line ending with this PR's number in the changelog of each part it changes ([CHANGELOG.md](../CHANGELOG.md) for the standard, the package's own for a framework part)

## Findings

<!--
self-check fails on a finding findings/ does not record. If this change makes
the detectors file one, run `node machinery/documentation/bin/cli.js detect .
--policy .docs-policy.yml --store findings`, set each new finding's
disposition, and add a line to findings/TRIAGE.md. Say here what you filed.
-->

## Tool repositories affected

<!-- Which repositories change behaviour when the sync reaches them, or "none". -->
