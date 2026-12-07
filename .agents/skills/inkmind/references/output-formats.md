# Output Formats & Pagination

InkMind generates all five output formats from one canonical `Notebook` schema so content stays consistent across media.

| Format | Generator | Key Features |
| :--- | :--- | :--- |
| **PDF** | Playwright Chromium (`render_pdf`) | Printable multi-page notebook, embedded OFL fonts, crisp KaTeX math, running headers & page numbers |
| **PNG** | Playwright + Pillow (`render_png_pages`) | Individual high-DPI page images (`page_001.png`, ...) tagged with target DPI |
| **SVG** | Native Vector Builder (`render_svg_pages`) | Editable vector pages (`page_001.svg`, ...) with paper grids/lines and nested vector diagrams |
| **HTML** | Jinja2 + Inline Assets (`render_html`) | Self-contained offline notebook with TOC sidebar, live search filter, KaTeX math, and `@media print` |
| **Markdown** | Canonical Serializer (`render_markdown`) | Portable editable `.md` with LaTeX `$$...$$` blocks, GFM comparison tables, diagram links, and citations |

## Supported Page Sizes (`PageLayout`)

- `A4_portrait` (`210mm × 297mm`) — default academic notebook
- `A4_landscape` (`297mm × 210mm`) — great for wide mind maps & comparison boards
- `US_letter` (`215.9mm × 279.4mm`)
- `custom` (any `width_mm` and `height_mm` between `50mm` and `1000mm`)

## Non-Splitting Pagination Policy

Atomic blocks (`formula`, `diagram`, `concept_core`, `example`, `comparison_table`) are kept whole and never split mid-equation or mid-diagram across page boundaries. Headings (`chapter_header`, `section_header`) stay attached to the block immediately following them.
