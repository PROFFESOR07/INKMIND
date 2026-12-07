---
name: inkmind-pdf
description: >-
  Generate clean, compact handwritten-style study notes PDF with continuous multi-topic
  page flow that minimizes blank space. Shortcut for `/inkmind --compact --flow`.
---

<arguments>$ARGUMENTS</arguments>

# `/inkmind-pdf` — Compact Continuous-Flow Study PDF

Shortcut preset equivalent to `/inkmind --compact --flow --formats pdf,png,html,markdown,svg $ARGUMENTS`.

## Steps
1. Call `parse_skill_command("/inkmind-pdf " + $ARGUMENTS)` to inspect any extra flags (`--whiteboard`, `--landscape`, `--level beginner`, `--diagrams`, `--provider ...`).
2. Follow the full [inkmind](../inkmind/SKILL.md) pedagogical workflow using `content_density="compact"`, `page_flow="continuous"`, and `minimize_blank_space=True` so new topics begin in available trailing page space and continue seamlessly onto the next page.
3. Export all requested formats (always including `pdf`), run `validate_notebook`, and inspect rendered PNG previews before replying.
