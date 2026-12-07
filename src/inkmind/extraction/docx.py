"""DOCX extraction module using python-docx."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from docx import Document as load_docx
from docx.document import Document as DocxDocument
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table
from docx.text.paragraph import Paragraph

from inkmind.exceptions import DocumentExtractionError
from inkmind.schemas.notebook import (
    ExtractedDocument,
    ExtractedImageRef,
    ExtractedSegment,
    ExtractedTable,
)


def _iter_block_items(doc: DocxDocument) -> Iterator[Paragraph | Table]:
    """Yield Paragraph and Table instances in true document body order."""
    body = doc.element.body
    for child in body.iterchildren():
        if isinstance(child, CT_P):
            yield Paragraph(child, doc)
        elif isinstance(child, CT_Tbl):
            yield Table(child, doc)


def extract_docx(path: Path, *, source_id: str = "doc_1") -> ExtractedDocument:
    """Extract headings, paragraphs, tables, and image refs from a DOCX file."""
    if not path.exists() or not path.is_file():
        raise DocumentExtractionError(f"DOCX file not found: {path}")

    try:
        doc = load_docx(str(path))
    except Exception as exc:
        raise DocumentExtractionError(f"Failed to open DOCX '{path.name}': {exc}") from exc

    warnings: list[str] = []
    all_headings: list[str] = []
    all_tables: list[ExtractedTable] = []
    all_images: list[ExtractedImageRef] = []

    props = doc.core_properties
    metadata = {
        "title": props.title or path.stem,
        "author": props.author or "",
        "subject": props.subject or "",
    }

    # Detect embedded inline shapes / images
    for img_idx, shape in enumerate(doc.inline_shapes, start=1):
        all_images.append(
            ExtractedImageRef(
                page_or_slide=None,
                image_index=img_idx,
                width=int(shape.width) if shape.width else None,
                height=int(shape.height) if shape.height else None,
                description=f"Embedded DOCX inline image {img_idx}",
            )
        )

    segments: list[ExtractedSegment] = []
    current_heading: str | None = None
    current_headings: list[str] = []
    current_lines: list[str] = []
    current_tables: list[ExtractedTable] = []
    segment_index = 1

    def flush_segment() -> None:
        nonlocal segment_index, current_heading, current_headings, current_lines, current_tables
        text = "\n\n".join(current_lines).strip()
        if text or current_tables:
            segments.append(
                ExtractedSegment(
                    index=segment_index,
                    label="section",
                    heading=current_heading,
                    text=text,
                    headings=list(current_headings),
                    tables=list(current_tables),
                    word_count=len(text.split()),
                )
            )
            segment_index += 1
        current_lines = []
        current_headings = []
        current_tables = []

    for item in _iter_block_items(doc):
        if isinstance(item, Paragraph):
            txt = item.text.strip()
            if not txt:
                continue
            style_name = (item.style.name if item.style else "") or ""
            if style_name.startswith("Heading") or style_name == "Title":
                is_major = style_name in {"Title", "Heading 1", "Heading 2"}
                if is_major and (current_lines or current_tables):
                    flush_segment()
                if is_major or current_heading is None:
                    current_heading = txt
                if txt not in current_headings:
                    current_headings.append(txt)
                if txt not in all_headings:
                    all_headings.append(txt)
                current_lines.append(txt)
            else:
                current_lines.append(txt)
        elif isinstance(item, Table):
            rows_clean = [
                [cell.text.strip().replace("\n", " ") for cell in row.cells]
                for row in item.rows
            ]
            if rows_clean:
                tbl = ExtractedTable(
                    page_or_slide=segment_index,
                    headers=rows_clean[0],
                    rows=rows_clean[1:],
                )
                current_tables.append(tbl)
                all_tables.append(tbl)

    flush_segment()

    if not segments:
        warnings.append(f"No extractable paragraph or table content found in '{path.name}'.")

    full_text = "\n\n".join(s.text for s in segments if s.text).strip()
    if all_images:
        # Attach image refs to first segment if page numbers aren't native to DOCX flow
        if segments:
            segments[0].image_refs = list(all_images)

    return ExtractedDocument(
        source_id=source_id,
        source_name=path.name,
        source_type="docx",
        source_path=str(path),
        title=metadata["title"],
        metadata=metadata,
        full_text=full_text,
        segments=segments,
        headings=all_headings,
        tables=all_tables,
        image_refs=all_images,
        warnings=warnings,
        chunk_count=len(segments) or 1,
    )
