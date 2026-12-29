# G-0036. One list of what never goes in a public repository

**Decision.** Five things never go in a public repository: private blade data and
anything computed from it; licensed material; commercially sensitive or partner
information; unpublished paper work until the paper is submitted; and passwords,
tokens and personal details. This covers every public place, such as branches, draft
pull requests, issues, commit messages, CI logs and docs sites.

New theory meant for a paper is developed in a private repository, its code included.
It enters a tool after submission, with its R and V manual pages and tests.

**Why.** The maintainer asked for the list (2026-12-29). Four of the five were already
rules, in separate places. Unpublished paper work was not, and it met two other
rules: a tool's R manual derives every formula its code evaluates
([G-0007](G-0007-one-docs-home-udrv.md)), and its evidence is public with it
([G-0024](G-0024-local-and-global-verification-and-validation.md)). Holding back only
the manual pages would leave the theory readable in the code, and the tool
undocumented. Holding back the code as well keeps every rule whole.

**Follows.** [data-and-security](../standards/data-and-security.md#what-never-goes-in-a-public-repository)
owns the list and links to the detailed rules, which are unchanged
([G-0032](G-0032-results-from-private-data-stay-private.md) among them). G-0007 and
G-0024 stand: they apply to new theory from the day it enters the tool.
