# Visual Design & Theme Guide (InkMind 2.0)

InkMind 2.0 separates three independent visual engines: **Authentic Handwriting**, **AI Image Generation**, and **Paper Composition**.

## InkMind 2.0 Built-In Themes

| Theme ID | Paper & Ink Identity | Default Handwriting | Best For |
| :--- | :--- | :--- | :--- |
| `academic_sketchbook` | Warm ivory ruled paper, black pen, yellow highlighter, blue margin ink | `academic_ink` (`Caveat` + `Patrick Hand`) | Compact academic study notes |
| `colourful_whiteboard` | Pure whiteboard surface, marker typography, red/blue/amber markers | `colourful_marker` (`Kalam` + `Patrick Hand`) | Visual conceptual walkthroughs |
| `engineering_journal` | Blueprint grid paper, black & cobalt ink, double-ink underlines | `engineering_draft` (`Architects Daughter`) | Engineering, circuits, math, CS |
| `illustrated_science_notebook` | Archival science paper, dot/pencil grain, teal & ochre accents | `science_pen` (`Caveat` + `Kalam`) | Detailed illustrated science guides |
| `personal_study_journal` | Cozy cream ruled paper, espresso ink, sienna & butter sticky notes | `casual_journal` (`Caveat` + `Patrick Hand`) | Personal informal study notes |

*(Legacy v1 IDs `minimal_notebook`, `whiteboard_classroom`, `engineering_notes`, and `visual_mind_map` remain supported as backward-compatible aliases.)*

## Content Density Modes

- **`compact` (Default):** Efficient paper utilization (~80–90% page fill), two-column `spread_pair` (`explanation` + `beside_explanation` visual plate), paired formula/analogy grids, minimal blank half-pages.
- **`descriptive`:** Deeper teaching spread, larger `16:9` / `below_explanation` illustrations, expanded step-by-step worked examples, and wider breathing room.
- **`revision`:** High-density last-minute recall sheet (definitions, formulas, comparisons, memory anchors).

## Typography, Subscripts & Superscripts

- Render full multi-term math inside `Formula.latex` (typeset by bundled KaTeX).
- Never render raw literal `_` or `^` characters for chemical/math indices or exponents inside prose, variable pills, tables, or diagram labels. Write clean Unicode (`H₂O`, `r²`, `θₜ`) or valid script notation (`H_2O`, `r^2`, `x_{t+1}`, `$\theta_t$`), which InkMind automatically converts to native HTML `<sub>`/`<sup>` and SVG `<tspan>` baseline-shifted glyphs.
- Wrap `snake_case` code identifiers in backticks (e.g., `` `learning_rate` ``) so underscores stay literal code.
