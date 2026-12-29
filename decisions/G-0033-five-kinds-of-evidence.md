# G-0033. Five kinds of evidence; only a comparison with measurements is validation

**Decision.** Every verification and validation check names its kind of evidence:
equations, numerics, code to code (the same model in another program), published
study, or measurement. Only a comparison with measurements is called validation.
The first three are verification; a published study is called a comparison with a
published study. The V manual keeps its letter and is called verification and
validation, where [G-0007](G-0007-one-docs-home-udrv.md) called it validation.

**Why.** The maintainer chose it (2026-12-29). The standard counted agreement with
a published design study as validation, but such a study is another calculation,
which can share the model's assumptions and errors. Naming the kind lets a reader
see what each check proves, and what has never been compared with a measurement.

**Follows.**
[verification and validation](../standards/verification_and_validation/README.md#kinds-of-evidence)
owns the rule. The split into local and global checks
([G-0024](G-0024-local-and-global-verification-and-validation.md),
[G-0026](G-0026-public-reference-designs-can-be-local.md)) is unchanged: it says
where a check lives, the kind says what it proves. Each tool names the kinds on
its V manual pages, and stops calling other evidence validation, when it next
changes them.
