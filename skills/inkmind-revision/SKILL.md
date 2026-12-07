---
name: inkmind-revision
description: >-
  Generate a rapid exam revision / cheat-sheet PDF with crisp definitions, formula blocks,
  memory traps, comparison matrices, and continuous dense packing.
---

<arguments>$ARGUMENTS</arguments>

# `/inkmind-revision` — Rapid Exam Revision & Cheat Sheet

Shortcut preset equivalent to `/inkmind --revision --flow $ARGUMENTS`.

## Steps
1. Call `parse_skill_command("/inkmind-revision " + $ARGUMENTS)` (`content_density="revision"`, `note_mode="revision"`, `learner_level="exam_revision"`, `page_flow="continuous"`).
2. Prioritize high-yield recall blocks: crisp non-circular definitions, boxed formulas with symbol legends, common misconceptions (`Watch out`), comparison tables, and `Quick Glossary`.
3. Export PDF and inspect pages to confirm crisp scannability without wasted space.
