# G-0038. Every decision has a number, and a yes that names it counts in any project

**Decision.** A decision for the maintainer is known by its repository and its pull
request or issue number. The maintainer's own words that name the number and say yes
settle it, whichever project they were given in. The project that owns the work records
the outcome on that pull request or issue and then removes `needs-decision`.

**Why.** The maintainer asked for a number for each item of work, with their answer tied
to it (2026-12-29). An answer such as "yes to all" reached the project that owned the
work without its question, so it was asked again. GitHub already numbers every issue and
pull request and keeps the history, so no other ticket system is needed.

- **The request is not edited, and names its commit**, so that a yes cannot come to cover
  something the maintainer never saw.
- **The record gives the outcome, not the words**, because several repositories are
  public.
- **A GitHub comment is not a yes by itself**, because agents post from the owner's
  account.
- **The project removes the label**, where before only the maintainer did. Otherwise each
  yes would need a second step from the maintainer. The label then means "not answered
  yet", so it is a queue and not a proof of approval; the record is there to check.

**Follows.** [planning](../standards/planning.md#decisions) owns the rule. What needs the
maintainer's yes is unchanged ([G-0035](G-0035-merge-when-checks-pass.md)), and a release
still needs its own.
