"""Integration tests verifying real PDF, PNG, SVG, HTML, and Markdown exports."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path

import pymupdf as fitz
from PIL import Image

from inkmind.config import InkMindSettings
from inkmind.exporters import export_notebook
from inkmind.intelligence import validate_notebook
from inkmind.rendering import render_notebook
from inkmind.schemas import Notebook

SAMPLE_JSON = Path(__file__).resolve().parents[1] / "examples" / "sample_notes.json"


def test_full_five_format_export_and_integrity(tmp_path: Path) -> None:
    nb = Notebook.model_validate(json.loads(SAMPLE_JSON.read_text(encoding="utf-8")))
    nb.page_layout.dpi = 150
    settings = InkMindSettings(workspace_roots=[tmp_path], output_dir=tmp_path)

    bundle = render_notebook(nb, embed_html_assets=True)
    exports = export_notebook(
        bundle,
        formats=("pdf", "png", "svg", "html", "markdown"),
        output_dir=tmp_path / "exported",
        base_name="gd_test",
        settings=settings,
    )

    # Verify PDF via PyMuPDF
    pdf_path = exports["pdf"]
    assert isinstance(pdf_path, Path) and pdf_path.exists()
    pdf_doc = fitz.open(str(pdf_path))
    assert pdf_doc.page_count == len(bundle.pages)
    full_pdf_text = "\n".join(pdf_doc.load_page(i).get_text("text") for i in range(pdf_doc.page_count))
    assert "Gradient Descent" in full_pdf_text
    pdf_doc.close()

    # Verify PNG pages via Pillow
    png_paths = exports["png"]
    assert isinstance(png_paths, list) and len(png_paths) == len(bundle.pages)
    for png in png_paths:
        with Image.open(png) as im:
            assert im.width > 500 and im.height > 500
            dpi = im.info.get("dpi")
            assert dpi is not None and round(dpi[0]) == 150

    # Verify SVG pages via XML parser
    svg_paths = exports["svg"]
    assert isinstance(svg_paths, list) and len(svg_paths) == len(bundle.pages)
    for svg in svg_paths:
        root = ET.fromstring(svg.read_text(encoding="utf-8"))
        assert root.tag.endswith("svg")

    # Verify HTML & Markdown
    html_path = exports["html"]
    md_path = exports["markdown"]
    assert isinstance(html_path, Path) and "inkmind-search" in html_path.read_text(encoding="utf-8")
    assert isinstance(md_path, Path) and "# Gradient Descent" in md_path.read_text(encoding="utf-8")

    # Run built-in validator over exports
    report = validate_notebook(
        bundle.notebook,
        rendered_pages=bundle.metadata["pages"],
        rendered_html=bundle.interactive_html,
        export_paths=exports,
    )
    assert report.passed, report.issues
