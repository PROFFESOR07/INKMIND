# Development Guide

## Running Tests & Quality Checks

```bash
# Run full test suite
pytest

# Run with verbose output
pytest -v

# Lint and format check
ruff check src tests

# Static type check
mypy src
```

## Module Ownership

- `src/inkmind/schemas/`: Pydantic models and validation rules (`Notebook`, `Concept`, `Diagram`, `QualityReport`, `ExtractedDocument`, `ContentAnalysis`).
- `src/inkmind/extraction/`: Format extractors (`pdf.py`, `pptx.py`, `docx.py`, `markdown.py`, `text.py`, `url.py`, `ocr.py`) and chunking (`base.py`).
- `src/inkmind/intelligence/`: Pedagogical pipeline (`analyse.py`, `concept_mapper.py`, `analogy_engine.py`, `note_composer.py`, `quality.py`, `llm_provider.py`).
- `src/inkmind/diagrams/`: Deterministic SVG generators (`flowchart.py`, `mindmap.py`, `concept_map.py`, `timeline.py`, `comparison.py`, `annotated_diagram.py`, `dispatcher.py`).
- `src/inkmind/rendering/`: Theme system (`themes.py`), intelligent pagination (`pagination.py`), math converter (`math_renderer.py`), Jinja templates (`templates/`, `components/`, `styles/`), and format renderers (`html_renderer.py`, `pdf_renderer.py`, `png_renderer.py`, `svg_renderer.py`, `markdown_renderer.py`).
- `src/inkmind/exporters/`: Multi-format export orchestration (`exporter.py`).
- `src/inkmind/mcp/`: FastMCP / MCPServer definition (`server.py`) and tool wrappers (`tools/`).

## Adding a New Theme

1. Add a `ThemeName` enum member in `src/inkmind/schemas/notebook.py`.
2. Define its `ThemeSpec` in `THEMES` (`src/inkmind/rendering/themes.py`), ensuring at most 4 primary ink/accent colors.
3. Add matching palette colors in `src/inkmind/diagrams/svg_utils.py`.
4. Add unit tests verifying HTML/SVG rendering and contrast.

## Adding a New Diagram Type

1. Add the enum value in `src/inkmind/schemas/diagram.py`.
2. Implement a renderer returning `(svg_xml, width, height)` in `src/inkmind/diagrams/`.
3. Register it in `src/inkmind/diagrams/dispatcher.py` and verify XML parsing in `tests/test_diagrams.py`.
