---
name: inkmind
description: >-
  Transform PDFs, slides, DOCX, Markdown, URLs, or topics into illustrated,
  handwritten-style educational notebooks via `/inkmind <features/keywords> <topic or files>`,
  with continuous page flow to minimize blank space, visual planning, AI illustration
  pipelines, handwriting kinematics, and PDF/PNG/SVG/HTML/Markdown exports.
---

<arguments>$ARGUMENTS</arguments>

# InkMind 2.0 — Visual & Handwritten Learning Notes Skill

**Understand deeply. Remember naturally.**

InkMind transforms raw educational material or direct topics into an illustrated, hand-created learning notebook rather than a generic summary or card-stacked slide deck.

## Unified Slash Command (`/inkmind`)

Invoke InkMind through **one slash command** `/inkmind [feature-keywords/flags] <topic or file>` — **or** use any dedicated preset command (`/inkmind-help`, `/inkmind-pdf`, `/inkmind-illustrated`, `/inkmind-compact`, `/inkmind-revision`, `/inkmind-diagrams`, `/inkmind-restyle`).

First step when `<arguments>` is non-empty: call MCP tool **`parse_skill_command(raw_command="/inkmind " + $ARGUMENTS)`** (or CLI `.venv/bin/inkmind command "/inkmind ..."`) to resolve exact customization parameters deterministically!

### Feature & Subfeature Flags / Keywords

| Subfeature | Flags or Keywords | Resulting Behavior |
| :--- | :--- | :--- |
| **Illustration-Heavy** | `--illustrated`, `illustrated`, `illustration-heavy`, `pictures` | `theme="illustrated_science_notebook"`, `content_density="descriptive"`, `include_optional_illustrations=True`, `image_quality="high"` |
| **Minimal Blank Space / Page Flow** | `--flow`, `--continuous`, `continuous`, `pack pages`, `minimize blank space` *(default)* | `page_flow="continuous"`, `minimize_blank_space=True`: starts the next topic right below the previous one in remaining space and continues cleanly across pages |
| **Topic-Per-Page** | `--topic-per-page`, `--atomic-pages` | `page_flow="topic_aligned"`, `minimize_blank_space=False` |
| **Density** | `--compact` *(default)*, `--descriptive` (`detailed`), `--revision` (`cheatsheet`, `cram`) | Controls 2-col spreads vs. expanded deep guide vs. exam cram sheet |
| **Diagrams** | `--diagrams`, `--diagrams-only`, `flowchart`, `timeline`, `concept map`, `mind map` | Prioritizes deterministic `generate_diagram` SVGs (`concept_map`, `process`, `timeline`, etc.) |
| **Themes** | `--theme <name>` or `sketchbook`, `whiteboard`, `blueprint` / `engineering`, `science`, `journal` | Selects paper texture, ink palette, and handwriting profile |
| **Level** | `--beginner` (`eli5`), `--intermediate`, `--advanced`, `--revision` | Adapts pedagogical depth, math rigor, and analogies |
| **Image Backend** | `--provider <host_llm\|none\|openai\|gemini\|local_sd\|local_flux>`, `--quality <standard\|high>`, `--no-images` | Uses host LLM's own image generator (`host_llm` / `attach_illustration`) or server APIs; never bills silently |
| **Page Setup & Outputs** | `--landscape`, `--portrait`, `--a4`, `--letter`, `--formats pdf,png`, `--pdf-only`, `--preview` | Controls sheet geometry, export formats, and PNG vision preview |
| **Restyle Existing** | `--restyle <notebook.json>` | Calls `update_notebook_style` without regenerating note text |
| **Help** | `--help`, `help` | Returns the full `/inkmind` command card without generating files |

**Examples:**
- `/inkmind --flow --compact battle of panipat`
- `/inkmind illustrated blueprint --landscape thermodynamics.pdf`
- `/inkmind revision exam cheatsheet --whiteboard machine learning`
- `/inkmind timeline concept map --diagrams French Revolution`

## Core Philosophy

1. **Teach, don't merely summarize:** Explain *what* a concept is, *why* it exists, *how* it works, and *when* to use it.
2. **Illustrations must demonstrate, not decorate:** Classify visual need (`essential`, `helpful`, `optional`, `none`) via `create_visual_plan`. Never embed long text inside generated images—overlay handwritten labels and arrows separately.
3. **Exact text & script typography:** Never use AI image generation to write educational prose. Render exact explanations through `render_handwriting` / InkMind's deterministic kinematic handwriting engine. **Never write raw `_` or `^` carelessly in notebooks:** put multi-term equations in `Formula.latex` (KaTeX), use clean Unicode (`H₂O`, `r²`, `θₜ`) or valid script notation (`H_2O`, `r^2`, `x_{t+1}`, `$\\theta_t$`)—which InkMind renders automatically as true `<sub>`/`<sup>` and SVG `<tspan>` subscripts/superscripts—and wrap code `snake_case` identifiers in backticks (e.g., `` `learning_rate` ``).
4. **Minimize blank space cleanly (`page_flow="continuous"`):** Default to compact continuous flow so when a topic finishes mid-page, the next topic starts immediately in the remaining space and finishes smoothly on the following page without stranding half-empty sheets.
5. **Honest transparency:** Never silently invoke a paid provider or fake generated images. When `INKMIND_IMAGE_PROVIDER=host_llm` (or `none` without a server API key), compile `ImagePrompt`s first and let the calling LLM (ChatGPT, Claude, Gemini, Antigravity) generate unlabelled sketches natively and pass them via `attach_illustration` or `pregenerated_image_base64` / `pregenerated_asset_path`.

## InkMind 2.0 Workflow (16 MCP Tools)

1. **Parse Command (if invoked via slash command):** Call `parse_skill_command` to resolve theme, density, `page_flow`, `minimize_blank_space`, `include_optional_illustrations`, diagram focus, and target topic/files.
2. **Extract:** Call `extract_document` on each supplied file, URL, or raw text. Inspect extraction warnings.
3. **Analyze:** Call `analyse_content` to uncover topics, prerequisites, formulas, relationships, and uncertainties ([concept-mapping.md](./references/concept-mapping.md)).
4. **Compose Pedagogical Content:** Author rich `Notebook` JSON (definitions, mechanisms, grounded analogies with limitations in [analogy-generation.md](./references/analogy-generation.md), worked examples, `source_references`) and pass to `generate_notes(structured_notes=...)`.
5. **Visual Plan & Host-LLM / Server Illustrations:** Run `create_visual_plan` (`include_optional=True` when `--illustrated`) to get exact `compiled_prompt` strings. If no server API key is configured (`host_llm` or `none`), generate unlabelled images with YOUR OWN native image tool and attach them via `attach_illustration` (returns a cached `pregenerated_asset_path`) or embed `pregenerated_image_base64` on `VisualPlan`. Use `generate_diagram` for structural SVGs ([diagram-guidelines.md](./references/diagram-guidelines.md)).
6. **Paper Layout & Style:** Use `compose_page` or `update_notebook_style` to apply theme, `content_density`, `page_flow` (`"continuous"` default or `"topic_aligned"`), and `minimize_blank_space`.
7. **Preview, Export & Validate:** Use `preview_notebook` for PNG previews, `export_notes` for `pdf`, `png`, `svg`, `html`, and `markdown`, and always run `validate_notebook` ([quality-assurance.md](./references/quality-assurance.md)). *(Or pass `structured_notes` into `create_notebook`.)*

## Reference Library

- [Pedagogy & Adaptive Depth](./references/pedagogy.md)
- [Concept Hierarchy & Relationships](./references/concept-mapping.md)
- [Analogy Generation Rules](./references/analogy-generation.md)
- [Visual Design & Theme Selection](./references/visual-design.md)
- [Diagram & Illustration Guidelines](./references/diagram-guidelines.md)
- [Quality Assurance Checklist](./references/quality-assurance.md)
- [Output Formats & Paper Density](./references/output-formats.md)
- [MCP Tool Usage & Schemas](./references/mcp-usage.md)
