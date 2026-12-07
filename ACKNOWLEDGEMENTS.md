# Acknowledgements & Third-Party Licenses

InkMind stands on open standards, open-source Python packages, and permissively licensed typography and math-rendering projects.

---

## Bundled Fonts (`src/inkmind/rendering/fonts/`)

All bundled typefaces are distributed under the **SIL Open Font License 1.1 (OFL-1.1)**. Exact license copies are preserved alongside the `.ttf` binaries in `src/inkmind/rendering/fonts/`:

| Typeface | Role in InkMind | License File |
| :--- | :--- | :--- |
| **Caveat** | Casual handwriting headings, callouts & labels | [`Caveat-OFL.txt`](src/inkmind/rendering/fonts/Caveat-OFL.txt) |
| **Patrick Hand** | Crisp printed-handwriting body notes | [`PatrickHand-OFL.txt`](src/inkmind/rendering/fonts/PatrickHand-OFL.txt) |
| **Kalam** (Regular & Bold) | Energetic pen notes, whiteboard emphasis & margin notes | [`Kalam-OFL.txt`](src/inkmind/rendering/fonts/Kalam-OFL.txt) |
| **Architects Daughter** | Engineering journal labels & drafted annotations | [`ArchitectsDaughter-OFL.txt`](src/inkmind/rendering/fonts/ArchitectsDaughter-OFL.txt) |
| **Inter** | High-clarity metadata, comparison tables & headers | [`Inter-OFL.txt`](src/inkmind/rendering/fonts/Inter-OFL.txt) |
| **JetBrains Mono** | Code blocks, terminal snippets & variable keys | [`JetBrainsMono-OFL.txt`](src/inkmind/rendering/fonts/JetBrainsMono-OFL.txt) |

---

## Bundled Math Rendering (`src/inkmind/rendering/assets/katex/`)

- **KaTeX** — Fast, self-contained LaTeX math typesetting embedded for offline HTML, PDF, and PNG rendering, licensed under the **MIT License**.

---

## Core Python Ecosystem

- **[Pydantic](https://docs.pydantic.dev/) & `pydantic-settings`** (MIT) — Typed notebook, diagram, visual plan, and configuration validation.
- **[Model Context Protocol Python SDK (`mcp`)](https://modelcontextprotocol.io/)** (MIT) — MCP server transport and tool registration (`inkmind-mcp`).
- **[Playwright for Python](https://playwright.dev/python/)** (Apache-2.0) — High-fidelity HTML/CSS/KaTeX/SVG-to-PDF and raster PNG page rendering.
- **[PyMuPDF (`pymupdf`)](https://pymupdf.readthedocs.io/)** (AGPL / Commercial — check PyMuPDF terms for closed-source distribution) — PDF text/structure extraction and PDF output verification.
- **[fontTools](https://fonttools.readthedocs.io/)** (MIT) — Extracting glyph contours into SVG paths for deterministic handwriting kinematics.
- **[Jinja2](https://jinja.palletsprojects.com/)** (BSD-3-Clause), **[markdown-it-py](https://markdown-it-py.readthedocs.io/)** (MIT), **[Pillow](https://python-pillow.org/)** (HPND/MIT-CMU), **[HTTPX](https://www.python-httpx.org/)** (BSD-3-Clause), **[python-pptx](https://python-pptx.readthedocs.io/)** (MIT), **[python-docx](https://python-docx.readthedocs.io/)** (MIT).
- **Optional extras:** `pytesseract` (Apache-2.0) for scanned-PDF OCR fallback; `cairosvg` (LGPL-3.0).
- **Development tooling:** `pytest`, `pytest-asyncio`, `ruff`, and `mypy`.

---

## Standards & Protocols

- **[Anthropic Agent Skills (`SKILL.md`)](https://agentskills.io/)** & **[Model Context Protocol (MCP)](https://modelcontextprotocol.io/)** — Inspiration for portable multi-client AI notebook orchestration.
- **[Contributor Covenant 2.1](https://www.contributor-covenant.org/)** — Community Code of Conduct template.
