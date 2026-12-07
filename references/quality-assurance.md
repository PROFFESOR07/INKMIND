# Quality Assurance Checklist

Always verify outputs with `validate_notebook` rather than assuming success because export commands exited cleanly.

## Four Validation Pillars

1. **Educational Accuracy**
   - Definitions are non-circular (do not just repeat the term name).
   - Explanations answer *what/why/how* thoroughly enough to read standalone.
   - Mathematical formulas have balanced LaTeX braces and match source symbols.
   - Analogies document limitations where they diverge from reality.
2. **Completeness & Source Fidelity**
   - Source headings and core concepts are reflected (`source_concept_coverage`).
   - Citations (`source_references`) preserve source filename and page/slide numbers.
   - Extraction warnings (scanned pages, missing OCR, embedded charts) appear in `uncertainties`.
3. **Visual Quality**
   - Rendered pages are non-empty (`block_count > 0`) and within height budget (`fill_ratio <= 1.05`).
   - Custom themes obey the ≤4 ink/accent colors rule.
   - Every diagram contains valid XML `<svg>` without `NaN` or empty nodes.
   - Rendered HTML contains zero unresolved template tags (`{{` / `{%`).
4. **Export Integrity**
   - **PDF:** Opens via PyMuPDF with `page_count > 0` and selectable text.
   - **PNG:** Opens via Pillow, meets minimum resolution, and is not blank/solid color.
   - **SVG:** Parses cleanly via `xml.etree.ElementTree` with `<svg>` root.
   - **HTML & Markdown:** Non-empty, structurally complete, and readable offline.
