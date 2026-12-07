---
name: inkmind-diagrams
description: >-
  Generate a structural diagram-first InkMind notebook emphasizing flowcharts, concept maps,
  timelines, comparison diagrams, and annotated schematics alongside handwritten prose.
---

<arguments>$ARGUMENTS</arguments>

# `/inkmind-diagrams` — Structural Vector Diagram Notebook

Shortcut preset equivalent to `/inkmind --diagrams --diagrams-only $ARGUMENTS`.

## Steps
1. Call `parse_skill_command("/inkmind-diagrams " + $ARGUMENTS)`.
2. Design purpose-built `generate_diagram` SVGs (`concept_map`, `flowchart`, `process`, `timeline`, `comparison`, `math_illustration`, `annotated_illustration`) using short 2–5 word labels so nothing truncates or collides.
3. Attach rendered diagrams cleanly to sections/concepts, compose with `page_flow="continuous"`, export PDF/PNG/SVG/HTML/Markdown, and inspect every PNG to verify crisp non-overlapping diagram labels.
