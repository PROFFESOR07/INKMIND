"""Tests for PDF, PPTX, DOCX, Markdown, TXT, chunking, and path sandboxing."""

from __future__ import annotations

from pathlib import Path

import pymupdf as fitz
import pytest
from docx import Document as DocxDocument
from pptx import Presentation

from inkmind.config import InkMindSettings
from inkmind.exceptions import DocumentExtractionError, PathSecurityError
from inkmind.extraction import chunk_document, extract_document, extract_multiple


def _create_sample_pdf(path: Path) -> None:
    doc = fitz.open()
    p1 = doc.new_page()
    p1.insert_text((72, 72), "Electromagnetic Induction", fontsize=20)
    p1.insert_text(
        (72, 110),
        "Faraday's Law is defined as induced voltage proportional to rate of flux change.",
        fontsize=11,
    )
    p2 = doc.new_page()
    p2.insert_text((72, 72), "Turns Ratio", fontsize=20)
    p2.insert_text((72, 110), "Vp / Vs = Np / Ns links primary and secondary windings.", fontsize=11)
    doc.save(str(path))
    doc.close()


def _create_sample_pptx(path: Path) -> None:
    prs = Presentation()
    slide1 = prs.slides.add_slide(prs.slide_layouts[1])
    slide1.shapes.title.text = "Startup Valuation Basics"
    slide1.placeholders[1].text = "Pre-money valuation precedes investment cash."
    slide1.notes_slide.notes_text_frame.text = "Emphasize pre vs post money formula."

    slide2 = prs.slides.add_slide(prs.slide_layouts[5])
    slide2.shapes.title.text = "Sample Cap Table"
    tbl_shape = slide2.shapes.add_table(2, 2, 100000, 1500000, 4000000, 1000000)
    tbl = tbl_shape.table
    tbl.cell(0, 0).text = "Holder"
    tbl.cell(0, 1).text = "Ownership"
    tbl.cell(1, 0).text = "Founders"
    tbl.cell(1, 1).text = "80%"
    prs.save(str(path))


def _create_sample_docx(path: Path) -> None:
    doc = DocxDocument()
    doc.add_heading("Neural Networks", level=1)
    doc.add_paragraph("Backpropagation computes parameter gradients via the chain rule.")
    tbl = doc.add_table(rows=2, cols=2)
    tbl.cell(0, 0).text = "Layer"
    tbl.cell(0, 1).text = "Activation"
    tbl.cell(1, 0).text = "Hidden"
    tbl.cell(1, 1).text = "ReLU"
    doc.save(str(path))


def test_pdf_extraction_preserves_pages_and_headings(tmp_path: Path) -> None:
    pdf_path = tmp_path / "transformer.pdf"
    _create_sample_pdf(pdf_path)

    doc = extract_document(pdf_path, allowed_roots=[tmp_path])
    assert doc.source_type == "pdf"
    assert len(doc.segments) == 2
    assert doc.segments[0].label == "page"
    assert "Electromagnetic Induction" in doc.headings
    assert "Faraday's Law" in doc.full_text


def test_pptx_extraction_preserves_slides_tables_and_notes(tmp_path: Path) -> None:
    pptx_path = tmp_path / "valuation.pptx"
    _create_sample_pptx(pptx_path)

    doc = extract_document(pptx_path, allowed_roots=[tmp_path])
    assert doc.source_type == "pptx"
    assert len(doc.segments) == 2
    assert doc.segments[0].speaker_notes == "Emphasize pre vs post money formula."
    assert len(doc.tables) == 1
    assert doc.tables[0].headers == ["Holder", "Ownership"]


def test_docx_extraction_preserves_headings_and_tables(tmp_path: Path) -> None:
    docx_path = tmp_path / "nn.docx"
    _create_sample_docx(docx_path)

    doc = extract_document(docx_path, allowed_roots=[tmp_path])
    assert doc.source_type == "docx"
    assert "Neural Networks" in doc.headings
    assert len(doc.tables) == 1
    assert doc.tables[0].rows[0] == ["Hidden", "ReLU"]


def test_markdown_and_text_extraction_and_chunking(tmp_path: Path) -> None:
    md_path = tmp_path / "notes.md"
    md_path.write_text(
        "# Optimization\n\n## Gradient Descent\nMoves downhill.\n\n| A | B |\n| --- | --- |\n| 1 | 2 |\n",
        encoding="utf-8",
    )
    txt_path = tmp_path / "topic.txt"
    txt_path.write_text("1. Overview\nGradient descent updates weights iteratively.\n", encoding="utf-8")

    docs = extract_multiple([md_path, txt_path], allowed_roots=[tmp_path])
    assert len(docs) == 2
    assert docs[0].tables[0].rows == [["1", "2"]]
    assert docs[1].source_type == "text"
    chunks = chunk_document(docs[0], max_words_per_chunk=5)
    assert len(chunks) >= 1


def test_path_sandboxing_blocks_outside_workspace(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    outside = tmp_path / "secret.txt"
    outside.write_text("do not read", encoding="utf-8")

    settings = InkMindSettings(workspace_roots=[workspace], output_dir=workspace / "out")
    with pytest.raises(PathSecurityError):
        extract_document(outside, settings=settings)


def test_unsupported_extension_raises(tmp_path: Path) -> None:
    bad = tmp_path / "archive.bin"
    bad.write_bytes(b"\x00\x01\x02")
    with pytest.raises(DocumentExtractionError):
        extract_document(bad, allowed_roots=[tmp_path])
