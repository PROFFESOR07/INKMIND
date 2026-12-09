# MCP Tool Usage & Orchestration (InkMind 2.0)

InkMind exposes **16 typed MCP tools** via `inkmind-mcp` (`stdio`, `sse`, or `streamable-http`).

## Complete Tool List

| Tool | Purpose |
| :--- | :--- |
| `parse_skill_command` | Parse `/inkmind <flags/keywords> <topic or files>` and preset commands (`/inkmind-illustrated`, `/inkmind-compact`, `/inkmind-revision`, etc.) |
| `extract_document` | Extract text, boundaries, headings, tables, images, and warnings from PDF, PPTX, DOCX, MD, TXT, or URL |
| `analyse_content` | Identify topics, prerequisites, formulas, relationships, and uncertainties |
| `generate_notes` | Compose or validate canonical `Notebook` JSON (`structured_notes`) |
| `create_visual_plan` | Classify visual value (`essential`, `helpful`, `optional`, `none`) and build concept-specific `ImagePrompt`s |
| `generate_illustration` | Generate concept-specific raster art via configured provider (`openai`, `gemini`, `local_sd`, `local_flux`), or return `compiled_prompt` so host LLMs can generate without an API key |
| `attach_illustration` | Cache & QC-validate an unlabelled illustration generated natively by the host LLM (ChatGPT, Claude, Gemini) via `image_base64` / `data:` URI or `image_path`, returning `pregenerated_asset_path` |
| `generate_diagram` | Generate deterministic vector SVGs (`flowchart`, `concept_map`, `mind_map`, `timeline`, `comparison`, `process`, `math_illustration`, `annotated_illustration`) |
| `render_handwriting` | Render exact text via deterministic baseline/spacing kinematics + `fontTools` SVG glyph paths |
| `compose_page` | Arrange explanations, illustrations, diagrams, and annotations into `compact`, `descriptive`, or `revision` spreads with `page_flow="continuous"` or `"topic_aligned"` |
| `render_notes` | Render interactive/paged HTML, Markdown, and layout telemetry |
| `preview_notebook` | Render PNG preview pages and optionally run vision-model QA |
| `update_notebook_style` | Change theme, density, `page_flow`, handwriting profile, page size, or orientation without regenerating content |
| `export_notes` | Export `pdf`, `png`, `svg`, `html`, and `markdown` with preserved `assets/` and `diagrams/` |
| `create_notebook` | One-step orchestration (`theme`, `content_density="compact"`, `image_generation`, `image_provider`, `image_quality`, `handwriting_style`, `page_size`, `orientation`, `export_formats`) |
| `validate_notebook` | Audit educational accuracy, image QC, duplicate/disconnected visuals, page utilization, and export file integrity |
