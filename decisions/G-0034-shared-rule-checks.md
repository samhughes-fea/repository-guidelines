# G-0034. Rules a script can check are checked in every repository, as a warning first

**Decision.** One shared workflow, `reusable-rules.yml`, checks three rules in every
tool repository: numbers for a published blade say where they come from, a new bug log
entry carries its required fields, and `src/` and `tests/` name nothing downstream.
`checks` in `repos.yml` says, for every repository at once, whether each check warns or
fails. A check starts as a warning and is set to fail when every repository passes.

For the first, a file that gives numbers for a published reference design says in the
same place that they are `published`, with the source, or computed from
`public-inputs`, with the inputs. The check asks for that line and reports file and line
only.

**Why.** The maintainer asked for it (2026-12-29): the rules were written, but nothing
showed where a repository did not follow them. Three other ways to find a private result
were considered and dropped. A list of the private numbers would publish them. Hashes of
them would too, because a number of a few digits is found by trying them all. A secret
holding them would need the private results copied into every public repository's
settings, would miss a rounded number, and gives nothing to a pull request from a fork.
Asking for the origin needs no private data, lets published reference values stay in
tests, and puts the claim beside the number, where anyone can check it. Its limit is
that it believes the claim.

**Follows.** [ci](../standards/ci.md#rule-checks) owns how the checks report. The
rules stay where they were:
[data-and-security](../standards/data-and-security.md#numbers-for-published-blades)
(with [G-0032](G-0032-results-from-private-data-stay-private.md)),
[documentation](../standards/documentation.md#bug-and-feature-logs) and
[architecture](../standards/architecture.md#across-the-suite).
