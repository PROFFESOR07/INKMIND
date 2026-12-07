---
name: inkmind-restyle
description: >-
  Restyle or reflow an existing InkMind Notebook JSON (theme, compact/descriptive/revision density,
  continuous/topic-aligned page flow, handwriting profile, orientation) without regenerating text.
---

<arguments>$ARGUMENTS</arguments>

# `/inkmind-restyle` — Restyle & Reflow Existing Notebook

Shortcut preset equivalent to `/inkmind --restyle $ARGUMENTS`.

## Steps
1. Call `parse_skill_command("/inkmind-restyle " + $ARGUMENTS)` to resolve the target Notebook JSON path and requested theme, density, `page_flow`, `handwriting_style`, or orientation.
2. Call `update_notebook_style` on the loaded Notebook JSON, then `compose_page` -> `export_notes` -> `validate_notebook`.
3. Inspect the resulting PNG previews and deliver the re-exported PDF and companion files.
