# G-0019. The generator becomes the one way files reach a repository

**Decision.** Two tools write files into other repositories today: the sync
(`scripts/render.py`, `sync.yml`) delivers the standard's thin files from
`repos.yml`, and the generator (`generator/`) renders the documentation domain's
adopter templates. The generator is the one that stays. It takes over the sync's
job once it can render every profile's files from `repos.yml` values with
generated regions (the `AGENTS.md` and `SECURITY.md` blocks), and open the pull
request itself. Until then the sync keeps running unchanged, and nothing new is
added to it that the generator could not later render.

**Why.** Two renderers mean two template formats, two idempotence rules and two
places to fix a delivery bug. The generator already has what the sync lacks: a
version recorded in every repository it touches (`GENERATED.md`), generated
regions that leave local edits alone, and pinning to a manifest release.

**Follows.** The steps and the test for switching over are in
[ROADMAP.md](../ROADMAP.md#converging-the-sync-and-the-generator).
[SYNC.md](../SYNC.md) says the sync is on its way out.
