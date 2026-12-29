# G-0007. One docs home per repository, as U/R/V/D manuals; no wiki

*Origin: implicit-geometry-kernel issue 90.*

**Decision.** Each repository's documentation is its Sphinx site on GitHub Pages,
organised as four manuals: U use, R reference theory with full derivations, V
validation, D development. There is no GitHub wiki. Markdown files elsewhere in
the repository are short signposts to the manual.

**Why.** One home avoids copies that drift. The U/R/V/D split, after Code_Aster,
separates how to use a tool from why it is right and how it was checked.

**Follows.** [documentation](../standards/documentation.md).

Superseded in part by [G-0033](G-0033-five-kinds-of-evidence.md) (what the V manual is called).
