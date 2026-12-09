---
name: inkmind-illustrated
description: >-
  Generate an illustration-heavy, detailed InkMind study notebook using `illustrated_science_notebook`,
  `descriptive` spread density, and `include_optional=True` visual planning. Shortcut for `/inkmind --illustrated`.
---

<arguments>$ARGUMENTS</arguments>

# `/inkmind-illustrated` — Illustration-Heavy Visual Study Notebook

Shortcut preset equivalent to `/inkmind --illustrated $ARGUMENTS`.

## Steps
1. Call `parse_skill_command("/inkmind-illustrated " + $ARGUMENTS)` — defaults to `theme="illustrated_science_notebook"`, `content_density="descriptive"`, `include_optional_illustrations=True`, `image_quality="high"`, and `page_flow="continuous"`.
2. Build rich `Notebook` JSON (using `Formula.latex` for equations and proper subscripts/superscripts—never bare `_`/`^` text leaks) and run `create_visual_plan(notebook=..., include_optional=True)`.
3. If an image provider (`openai`, `gemini`, `local_sd`, `local_flux`) or pregenerated raster illustrations are available, generate unlabelled hand-drawn scenes and let InkMind overlay separate handwritten labels. If `INKMIND_IMAGE_PROVIDER=none`, inform the user honestly and either include structural `generate_diagram` SVGs or preserve `PENDING AI ILLUSTRATION` plates cleanly as requested.
4. Export to PDF/PNG/HTML/SVG/Markdown, validate via `validate_notebook`, and visually inspect PNG pages.
