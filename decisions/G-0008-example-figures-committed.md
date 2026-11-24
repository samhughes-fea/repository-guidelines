# G-0008. Example figures are committed and embedded in their READMEs

**Decision.** Example scripts' PNG figures are committed, not git-ignored, and
shown in each example's README. A regenerated PNG is committed only when the
example's subject changed. Generated meshes and large exports are not committed.

**Why.** A reader on GitHub sees the result without running anything; font
rendering differs between machines, so regenerating every figure would churn.

**Follows.** [documentation](../standards/documentation.md#figures).
