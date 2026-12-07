# InkMind Roadmap

## Implemented in v0.1.0
- Portable Agent Skill (`SKILL.md` + 8 `references/` guides).
- FastMCP / MCPServer v2-compatible server exposing all 8 tools (`extract_document`, `analyse_content`, `generate_notes`, `generate_diagram`, `render_notes`, `export_notes`, `create_notebook`, `validate_notebook`).
- Multi-format extraction: PDF (PyMuPDF + table/image/scan detection + optional Tesseract OCR), PPTX (including speaker notes), DOCX, Markdown, TXT, and public HTTP/HTTPS URLs.
- Deterministic pedagogical engine + optional model-agnostic adapters (`OpenAICompatibleProvider`, `AnthropicProvider`, `GeminiProvider`).
- 8 SVG diagram types (`flowchart`, `process`, `concept_map`, `mind_map`, `timeline`, `comparison`, `math_illustration`, `annotated_illustration`).
- 5 built-in handwritten visual themes + `custom` theme support, bundled OFL fonts, and offline KaTeX math rendering.
- Multi-format export to PDF, PNG, SVG, HTML, and Markdown with automated quality validation.

## Planned Enhancements
- **v0.2.0 — Spaced Repetition & Flashcard Export:** Export Anki `.apkg` / CSV active-recall decks directly from `MemoryAnchors` and `Concept` definitions.
- **v0.3.0 — Multi-Document Cross-Lecture Synthesis:** Dedicated cross-lecture contradiction detection and automatic prerequisite bridge chapters when combining 5+ decks.
- **v0.4.0 — Vision-Assisted Diagram Extraction:** Optional vision captioning hook for scanned whiteboard photos and embedded PDF charts.
- **v0.5.0 — Interactive Canvas Annotations:** Bidirectional SVG margin annotation editing inside the interactive HTML viewer.
