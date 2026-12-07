# InkMind Roadmap

This roadmap reflects the current state of the repository honestly—separating what already works today from active engineering priorities and future exploration.

---

## Completed (`v0.1.0` – `v0.2.0`)

- **Multi-format document ingestion:** Extraction from PDF (`pymupdf`), PPTX (`python-pptx`), DOCX (`python-docx`), Markdown, plain text, URLs, and multi-document batches (`src/inkmind/extraction/`).
- **Pedagogical composition & quality checks:** Concept structuring, explanations, analogies, memory anchors, prerequisite graphs, and automated quality validation (`validate_notebook`) scoring completeness and rendering integrity (`src/inkmind/intelligence/`).
- **Three-engine InkMind 2.0 visual pipeline:**
  - **Handwriting kinematics engine** (`src/inkmind/handwriting/`): 5 handwriting profiles, deterministic `fontTools` SVG glyph outlines, baseline drift/jitter, hand-drawn underlines, ink arrows, highlighter sweeps, plus pluggable `HandwritingBackend` interface.
  - **Visual planning & AI image orchestration** (`src/inkmind/imaging/`): Prompt builder enforcing unlabelled art, OpenAI / Gemini / Local SD / FLUX / pregenerated adapters, SHA-256 disk caching, QC validation, and safe `none` default (`Pending AI Illustration` placeholder frames when no provider is configured).
  - **Paper composer & multi-page flow** (`src/inkmind/rendering/`): `compact`, `descriptive`, and `revision` density modes; continuous cross-page flow (`page_flow="continuous"`) to minimize trailing whitespace; dot, graph, ruled, and plain sketchbook textures; 6 themes (`academic_sketchbook`, `colourful_whiteboard`, `engineering_journal`, `illustrated_science_notebook`, `personal_study_journal`, `custom`).
- **Deterministic SVG diagram library:** `flowchart`, `concept_map`, `mind_map`, `timeline`, `comparison`, `process`, `math_illustration`, and `annotated_illustration` presets (`src/inkmind/diagrams/`).
- **Five-format exporter:** Searchable PDF, high-DPI PNG, layered SVG, interactive standalone HTML with search & KaTeX math, and clean Markdown (`src/inkmind/exporters/`).
- **15-tool MCP server & portable slash-command router:** Sandboxed path validation (`inkmind-mcp`), CLI (`inkmind`), root `SKILL.md`, `skills/inkmind*` slash presets, and `/inkmind-help` (`src/inkmind/mcp/`, `src/inkmind/skill_router.py`).

---

## Current Priorities (`v0.2.x` Hardening)

- **CI & cross-platform verification:** Automated GitHub Actions testing across Python `3.11`, `3.12`, and `3.13` with Ruff, Mypy, and Playwright Chromium export tests.
- **Playwright dependency clarity & lighter fallbacks:** Improve headless browser startup diagnostics and optional pure-SVG/HTML preview modes when Chromium is unavailable.
- **Richer diagram auto-layout:** Better edge routing and automatic label collision avoidance in multi-branch `concept_map` and `mind_map` SVGs.
- **Additional subject showcase packs:** Expand verified multi-discipline examples (organic chemistry mechanisms, algorithms & recursion traces, macroeconomics).
- **End-to-end client verification docs:** Document runtime testing results separately for Claude Code, OpenAI Codex, Antigravity, and Cursor MCP setups.

---

## Planned (`v0.3.0`)

- **Live neural handwriting backend adapter:** Connect `HttpSynthesisBackend` to an optional local stroke-synthesis microservice (preserving local `fontTools` fallback when offline).
- **Interactive web studio / live previewer:** Local browser inspector to tweak theme variables, pen jitter, density, and individual diagram layouts before exporting PDF/PNG.
- **Bespoke diagram generators:** Sequence diagrams, circuit schematics, biological cycle loops, and coordinate-axis function plots in `src/inkmind/diagrams/`.
- **Optional OCR pipeline polish:** Strengthen scanned-PDF fallback workflows (`pytesseract` / optional `[ocr]` extra) and preserve page provenance citations.
- **Theme preset marketplace / JSON validator:** Strict CLI validation and preview swatches for community-contributed `custom` themes.

---

## Long-Term Vision

- **Spaced-repetition & active-recall exports:** Export notebook key takeaways, misconceptions, and cloze flashcards to Anki (`.apkg`) and Obsidian study vaults.
- **Localized script typography:** Bundled open-source handwriting font stacks and RTL/Devanagari/CJK layout testing for multilingual study notes.
- **Collaborative classroom decks:** Multi-chapter curriculum books with cross-chapter glossaries, shared visual style sheets, and citation indices.

---

Have a feature idea or priority? Open a [Feature Request](https://github.com/PROFFESOR07/INKMIND/issues/new?template=feature_request.yml) or browse [docs/GOOD_FIRST_ISSUES.md](docs/GOOD_FIRST_ISSUES.md).
