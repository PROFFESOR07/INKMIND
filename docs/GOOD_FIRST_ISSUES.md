# Good First Issues & Beginner-Friendly Contributions

Looking to make your first contribution to **InkMind**? Below are 10 focused, well-scoped tasks across themes, diagrams, extraction, accessibility, documentation, and tests.

> [!TIP]
> Maintainers can publish these directly as GitHub Issues using the suggested titles and labels (`good first issue`, `help wanted`, `documentation`, `visual-quality`, `enhancement`).
> Before starting work on one, check the [GitHub Issues tab](https://github.com/PROFFESOR07/INKMIND/issues) to see if someone has already claimed it.

---

### 1. `[Theme]: Add Solarized Warm & Pastel Botanical community themes`
- **Labels:** `good first issue`, `enhancement`, `visual-quality`
- **Where to look:** [`src/inkmind/rendering/themes.py`](../src/inkmind/rendering/themes.py), [`docs/THEMES.md`](THEMES.md)
- **What to do:** Add two cohesive notebook palettes pairing existing SIL OFL bundled fonts with warm cream/sage paper accents, ensuring >= 4.5:1 text contrast.
- **Done when:** Both themes render cleanly across compact/descriptive layouts and pass `validate_notebook`.

### 2. `[Diagram]: Add auto-wrapping & collision padding for long concept_map node labels`
- **Labels:** `good first issue`, `enhancement`, `visual-quality`
- **Where to look:** [`src/inkmind/diagrams/concept_map.py`](../src/inkmind/diagrams/concept_map.py), [`src/inkmind/diagrams/svg_utils.py`](../src/inkmind/diagrams/svg_utils.py)
- **What to do:** Wrap multi-word node labels onto 2–3 lines inside rounded nodes and dynamically resize pill/box dimensions so labels never clip or truncate unexpectedly.
- **Done when:** Unit tests verify bounding box growth for 40+ character node titles and generated SVGs validate as clean XML.

### 3. `[Extraction]: Preserve PPTX speaker notes with explicit slide citations`
- **Labels:** `good first issue`, `enhancement`
- **Where to look:** [`src/inkmind/extraction/pptx.py`](../src/inkmind/extraction/pptx.py), `tests/`
- **What to do:** Ensure slide speaker notes extracted via `python-pptx` are clearly delimited from slide bullet text and carry `[Slide N Speaker Notes]` provenance metadata.
- **Done when:** Synthetic `.pptx` fixture test verifies slide body + speaker notes extraction without mixing order.

### 4. `[A11y]: Improve high-contrast badge & alt-text generation in standalone HTML export`
- **Labels:** `good first issue`, `visual-quality`, `accessibility`
- **Where to look:** [`src/inkmind/rendering/html_renderer.py`](../src/inkmind/rendering/html_renderer.py), [`src/inkmind/rendering/components/`](../src/inkmind/rendering/components/)
- **What to do:** Ensure every embedded raster illustration and SVG diagram emits descriptive `alt` / `aria-label` text synthesized from its title, caption, and overlay labels, and verify keyboard navigation in the HTML toolbar.
- **Done when:** Rendered standalone HTML includes semantic landmarks and non-empty labels checked by tests.

### 5. `[Diagrams]: Add Venn / Euler 2-set & 3-set overlap template to comparison.py`
- **Labels:** `good first issue`, `enhancement`, `help wanted`
- **Where to look:** [`src/inkmind/diagrams/comparison.py`](../src/inkmind/diagrams/comparison.py), [`src/inkmind/diagrams/dispatcher.py`](../src/inkmind/diagrams/dispatcher.py)
- **What to do:** Add an optional Venn overlap layout variant for comparing two overlapping concepts (unique left, shared intersection, unique right) in sketchy SVG style.
- **Done when:** `generate_diagram` renders the Venn comparison variant cleanly on light and dark themes.

### 6. `[CLI]: Add --preset flag mapping directly to skill preset names in inkmind build`
- **Labels:** `good first issue`, `enhancement`
- **Where to look:** [`src/inkmind/cli.py`](../src/inkmind/cli.py), [`src/inkmind/skill_router.py`](../src/inkmind/skill_router.py)
- **What to do:** Allow `inkmind build notes.md --preset illustrated` (or `pdf`, `compact`, `diagrams`, `revision`) to reuse `skill_router` preset defaults without repeating long flag chains.
- **Done when:** CLI tests cover each preset alias and `inkmind build --help` documents the options.

### 7. `[Imaging]: Add configurable retry + backoff helper for transient 429/503 API errors`
- **Labels:** `good first issue`, `enhancement`
- **Where to look:** [`src/inkmind/imaging/providers.py`](../src/inkmind/imaging/providers.py), [`src/inkmind/imaging/manager.py`](../src/inkmind/imaging/manager.py)
- **What to do:** Add bounded exponential backoff (with clear `max_retries` config) for transient `HTTP 429`/`503` responses in external/local HTTP image providers, falling back cleanly to placeholder plates if retries exhaust.
- **Done when:** Mocked `httpx.MockTransport` unit tests verify retry recovery and graceful failure without network calls.

### 8. `[PDF/Markdown]: Preserve code fence language tags and multi-column list indentation cleanly`
- **Labels:** `good first issue`, `bug`
- **Where to look:** [`src/inkmind/extraction/markdown.py`](../src/inkmind/extraction/markdown.py), [`src/inkmind/rendering/markdown_renderer.py`](../src/inkmind/rendering/markdown_renderer.py)
- **What to do:** Round-trip Markdown inputs containing fenced code blocks (`python`, `bash`, `sql`) cleanly without losing syntax fences during segment extraction or Markdown export.
- **Done when:** Regression test confirms code fences survive `extract -> compose -> export(markdown)`.

### 9. `[Docs]: Add step-by-step Windows WSL2 & PowerShell verification guide + troubleshooting`
- **Labels:** `good first issue`, `documentation`
- **Where to look:** [`docs/INSTALLATION.md`](INSTALLATION.md), [`docs/MCP_SETUP.md`](MCP_SETUP.md), [`CONTRIBUTING.md`](../CONTRIBUTING.md)
- **What to do:** Expand platform setup troubleshooting with common Windows venv activation, Playwright Chromium missing shared library fixes, and MCP JSON path escaping (`C:\\...`).
- **Done when:** Reviewed against both PowerShell and WSL2 commands for accuracy.

### 10. `[Showcase]: Create an Algorithms & Complexity or Organic Chemistry showcase script`
- **Labels:** `good first issue`, `documentation`, `help wanted`
- **Where to look:** [`examples/demos/generate_cell_showcase.py`](../examples/demos/generate_cell_showcase.py), [`docs/SHOWCASE.md`](SHOWCASE.md)
- **What to do:** Author a self-contained demo script generating a multi-page showcase notebook with deterministic SVGs, worked examples, and KaTeX formulas under `examples/generated/`, running clean with `INKMIND_IMAGE_PROVIDER=none`.
- **Done when:** Script runs with zero external API keys, scores `100/100` in `validate_notebook`, and passes `ruff check`.
