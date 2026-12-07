"""PDF extraction module using PyMuPDF (fitz)."""

from __future__ import annotations

import io
import logging
import statistics
from pathlib import Path

import pymupdf as fitz
from PIL import Image

from inkmind.exceptions import DocumentExtractionError
from inkmind.extraction.ocr import is_ocr_available, ocr_image
from inkmind.schemas.notebook import (
    ExtractedDocument,
    ExtractedImageRef,
    ExtractedSegment,
    ExtractedTable,
)

logger = logging.getLogger("inkmind.extraction.pdf")


def _extract_headings_from_dict(page_dict: dict) -> list[str]:
    """Infer headings on a PDF page from span font sizes relative to body median."""
    spans: list[tuple[float, bool, str]] = []
    sizes: list[float] = []

    for block in page_dict.get("blocks", []):
        if block.get("type") != 0:
            continue
        for line in block.get("lines", []):
            line_text_parts: list[str] = []
            line_sizes: list[float] = []
            line_bold = False
            for span in line.get("spans", []):
                txt = span.get("text", "").strip()
                if not txt:
                    continue
                sz = float(span.get("size", 11.0))
                flags = int(span.get("flags", 0))
                font_name = str(span.get("font", "")).lower()
                is_bold = bool(flags & 16) or "bold" in font_name or "heavy" in font_name
                line_text_parts.append(txt)
                line_sizes.append(sz)
                sizes.append(sz)
                if is_bold:
                    line_bold = True
            joined = " ".join(line_text_parts).strip()
            if joined and line_sizes:
                spans.append((max(line_sizes), line_bold, joined))

    if not sizes:
        return []

    median_size = statistics.median(sizes)
    headings: list[str] = []
    seen: set[str] = set()
    for sz, is_bold, text in spans:
        if len(text) < 2 or len(text) > 120:
            continue
        if text.endswith(".") and len(text.split()) > 10:
            continue
        if sz >= median_size * 1.18 or (is_bold and sz >= median_size * 1.04 and len(text.split()) <= 12):
            if text not in seen:
                seen.add(text)
                headings.append(text)
    return headings


def extract_pdf(
    path: Path,
    *,
    source_id: str = "doc_1",
    enable_ocr: bool = False,
    tesseract_cmd: str = "tesseract",
    ocr_lang: str = "eng",
) -> ExtractedDocument:
    """Extract structured text, headings, tables, image refs, and page boundaries from a PDF."""
    if not path.exists() or not path.is_file():
        raise DocumentExtractionError(f"PDF file not found: {path}")

    warnings: list[str] = []
    segments: list[ExtractedSegment] = []
    all_headings: list[str] = []
    all_tables: list[ExtractedTable] = []
    all_images: list[ExtractedImageRef] = []

    try:
        doc = fitz.open(str(path))
    except Exception as exc:
        raise DocumentExtractionError(f"Failed to open PDF '{path.name}': {exc}") from exc

    try:
        if doc.is_encrypted:
            raise DocumentExtractionError(
                f"PDF '{path.name}' is encrypted/password-protected and cannot be extracted."
            )

        raw_meta = doc.metadata or {}
        metadata = {
            "page_count": doc.page_count,
            "title": raw_meta.get("title") or path.stem,
            "author": raw_meta.get("author") or "",
            "subject": raw_meta.get("subject") or "",
            "creator": raw_meta.get("creator") or "",
        }

        ocr_ready = enable_ocr and is_ocr_available(tesseract_cmd)
        if enable_ocr and not ocr_ready:
            warnings.append(
                "OCR was requested, but pytesseract/tesseract binary is not available on this host."
            )

        for idx in range(doc.page_count):
            page_num = idx + 1
            page = doc.load_page(idx)
            page_rect = page.rect
            page_area = max(1.0, float(page_rect.width * page_rect.height))

            text = page.get_text("text").strip()
            page_dict = page.get_text("dict")
            page_headings = _extract_headings_from_dict(page_dict)

            # Image detection and image-heavy / scanned check
            page_images = page.get_images(full=True)
            seg_images: list[ExtractedImageRef] = []
            image_area_estimate = 0.0
            for img_idx, img_info in enumerate(page_images):
                xref = img_info[0]
                w = int(img_info[2]) if len(img_info) > 2 else None
                h = int(img_info[3]) if len(img_info) > 3 else None
                rects = page.get_image_rects(xref)
                for r in rects:
                    image_area_estimate += float(r.width * r.height)
                ref = ExtractedImageRef(
                    page_or_slide=page_num,
                    image_index=img_idx + 1,
                    width=w,
                    height=h,
                    description=f"Embedded PDF image on page {page_num}",
                )
                seg_images.append(ref)
                all_images.append(ref)

            image_coverage = image_area_estimate / page_area
            is_scanned = len(text) < 40 and len(seg_images) > 0
            if image_coverage > 0.45 and len(text) < 120:
                warnings.append(
                    f"Page {page_num} is image-heavy ({image_coverage:.0%} image coverage); "
                    "visual diagrams may carry information beyond extracted text."
                )

            ocr_used = False
            if is_scanned:
                if ocr_ready:
                    pix = page.get_pixmap(dpi=220)
                    pil_img = Image.open(io.BytesIO(pix.tobytes("png")))
                    ocr_text, ocr_warn = ocr_image(pil_img, tesseract_cmd=tesseract_cmd, lang=ocr_lang)
                    if ocr_warn:
                        warnings.append(f"Page {page_num}: {ocr_warn}")
                    if ocr_text:
                        text = ocr_text
                        ocr_used = True
                else:
                    warnings.append(
                        f"Page {page_num} appears scanned or image-only with very little extractable text."
                    )

            # Table extraction via PyMuPDF
            seg_tables: list[ExtractedTable] = []
            try:
                finder = page.find_tables()
                for tbl in getattr(finder, "tables", []):
                    rows_raw = tbl.extract()
                    if not rows_raw:
                        continue
                    cleaned_rows = [
                        [str(cell or "").strip().replace("\n", " ") for cell in row]
                        for row in rows_raw
                    ]
                    headers = cleaned_rows[0] if cleaned_rows else []
                    body_rows = cleaned_rows[1:] if len(cleaned_rows) > 1 else []
                    extracted_tbl = ExtractedTable(
                        page_or_slide=page_num,
                        headers=headers,
                        rows=body_rows,
                    )
                    seg_tables.append(extracted_tbl)
                    all_tables.append(extracted_tbl)
            except Exception as exc:
                logger.debug("Table detection skipped on page %s: %s", page_num, exc)

            for heading_txt in page_headings:
                if heading_txt not in all_headings:
                    all_headings.append(heading_txt)

            segments.append(
                ExtractedSegment(
                    index=page_num,
                    label="page",
                    heading=page_headings[0] if page_headings else None,
                    text=text,
                    headings=page_headings,
                    tables=seg_tables,
                    image_refs=seg_images,
                    is_scanned=is_scanned,
                    ocr_used=ocr_used,
                    word_count=len(text.split()),
                )
            )

        full_text = "\n\n".join(
            f"--- Page {s.index} ---\n{s.text}" for s in segments if s.text
        ).strip()

        if not full_text:
            warnings.append(
                f"No extractable text was found in '{path.name}'. The PDF may be scanned or purely graphical."
            )

        return ExtractedDocument(
            source_id=source_id,
            source_name=path.name,
            source_type="pdf",
            source_path=str(path),
            title=metadata.get("title") or path.stem,
            metadata=metadata,
            full_text=full_text,
            segments=segments,
            headings=all_headings,
            tables=all_tables,
            image_refs=all_images,
            warnings=warnings,
            chunk_count=len(segments),
        )
    finally:
        doc.close()
