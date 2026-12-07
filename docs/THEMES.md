# Visual Themes & Handwriting Profiles (InkMind 2.0)

## Primary InkMind 2.0 Themes

1. **`academic_sketchbook`** (Default) — Warm ivory ruled paper, black pen handwriting (`Caveat` + `Patrick Hand`), yellow highlighter sweeps, blue pen annotations, pencil-sketch illustration style, and compact layouts.
2. **`colourful_whiteboard`** — Bright whiteboard surface, marker typography (`Kalam` + `Patrick Hand`), crimson/sky-blue/amber markers, hand-drawn arrows, and marker-diagram illustration style.
3. **`engineering_journal`** — Precision blueprint grid paper, technical handwriting (`Architects Daughter` + `JetBrains Mono`), boxed headings, double-ink underlines, and technical cross-section styling.
4. **`illustrated_science_notebook`** — Archival warm paper with subtle sketch texture, deep ink, forest teal & botanical ochre accents, and coloured-pencil illustration framing.
5. **`personal_study_journal`** — Cozy cream ruled journal, warm espresso pen, sienna highlights, personal sticky notes, and ink-and-wash framing.
6. **`custom`** — Configure custom `pen_color`, `highlighter_color`, `accent_colors` (max 4 ink/accent colors total), `illustration_style`, `handwriting_style`, `paper_pattern` (`lined` | `grid` | `dot` | `sketch_paper` | `blank`), `content_density`, and `page_orientation`.

*Backward compatibility:* v1 theme names (`minimal_notebook`, `whiteboard_classroom`, `engineering_notes`, `visual_mind_map`) resolve cleanly to their corresponding v2 themes.

## Bundled Fonts & Licenses (`src/inkmind/rendering/fonts/`)

All bundled fonts are licensed under the **SIL Open Font License 1.1 (OFL-1.1)**:
- `Caveat.ttf` (`Caveat-OFL.txt`)
- `PatrickHand-Regular.ttf` (`PatrickHand-OFL.txt`)
- `Kalam-Regular.ttf` / `Kalam-Bold.ttf` (`Kalam-OFL.txt`)
- `ArchitectsDaughter-Regular.ttf` (`ArchitectsDaughter-OFL.txt`)
- `Inter.ttf` (`Inter-OFL.txt`)
- `JetBrainsMono.ttf` (`JetBrainsMono-OFL.txt`)

Offline mathematical rendering uses locally bundled **KaTeX** (`src/inkmind/rendering/assets/katex/`, **MIT License**).
