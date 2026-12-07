---
name: inkmind-compact
description: >-
  Generate space-efficient, continuous-flow InkMind study notes minimizing blank page gaps
  by pairing diagrams/analogies side-by-side and flowing topics seamlessly across page breaks.
---

<arguments>$ARGUMENTS</arguments>

# `/inkmind-compact` — Zero-Waste Compact Multi-Topic Notes

Shortcut preset equivalent to `/inkmind --compact --flow --minimize-blank-space $ARGUMENTS`.

## Steps
1. Call `parse_skill_command("/inkmind-compact " + $ARGUMENTS)` with `content_density="compact"`, `page_flow="continuous"`, and `minimize_blank_space=True`.
2. Compose crisp, dense pedagogical notes with paired two-column spreads (`spread_pair`, `compact_grid_pair`) and continuous cross-page topic starts (`(cont.)`).
3. Verify page fill ratios (`validate_notebook` + PNG inspection) and export PDF alongside PNG/HTML/SVG/Markdown.
