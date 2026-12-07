"""PPTX extraction module using python-pptx."""

from __future__ import annotations

import logging
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

from inkmind.exceptions import DocumentExtractionError
from inkmind.schemas.notebook import (
    ExtractedDocument,
    ExtractedImageRef,
    ExtractedSegment,
    ExtractedTable,
)

logger = logging.getLogger("inkmind.extraction.pptx")


def extract_pptx(path: Path, *, source_id: str = "doc_1") -> ExtractedDocument:
    """Extract slide titles, text, tables, images, and speaker notes from a PPTX deck."""
    if not path.exists() or not path.is_file():
        raise DocumentExtractionError(f"PPTX file not found: {path}")

    try:
        prs = Presentation(str(path))
    except Exception as exc:
        raise DocumentExtractionError(f"Failed to open PPTX '{path.name}': {exc}") from exc

    warnings: list[str] = []
    segments: list[ExtractedSegment] = []
    all_headings: list[str] = []
    all_tables: list[ExtractedTable] = []
    all_images: list[ExtractedImageRef] = []

    core_props = prs.core_properties
    metadata = {
        "slide_count": len(prs.slides),
        "title": core_props.title or path.stem,
        "author": core_props.author or "",
        "subject": core_props.subject or "",
    }

    for idx, slide in enumerate(prs.slides):
        slide_num = idx + 1
        title_text: str | None = None
        if slide.shapes.title and slide.shapes.title.has_text_frame:
            candidate = slide.shapes.title.text_frame.text.strip()
            if candidate:
                title_text = candidate
                if candidate not in all_headings:
                    all_headings.append(candidate)

        body_parts: list[str] = []
        seg_tables: list[ExtractedTable] = []
        seg_images: list[ExtractedImageRef] = []
        slide_headings: list[str] = [title_text] if title_text else []

        img_counter = 0
        for shape in slide.shapes:
            # Skip repeating the title shape verbatim in body
            if slide.shapes.title is not None and shape == slide.shapes.title:
                continue

            if shape.has_text_frame:
                lines: list[str] = []
                for p in shape.text_frame.paragraphs:
                    txt = p.text.strip()
                    if not txt:
                        continue
                    indent = "  " * int(getattr(p, "level", 0) or 0)
                    lines.append(f"{indent}- {txt}" if p.level > 0 else txt)
                if lines:
                    body_parts.append("\n".join(lines))

            if shape.has_table:
                tbl = shape.table
                rows_clean = [
                    [cell.text.strip().replace("\n", " ") for cell in row.cells]
                    for row in tbl.rows
                ]
                if rows_clean:
                    extracted_tbl = ExtractedTable(
                        page_or_slide=slide_num,
                        headers=rows_clean[0],
                        rows=rows_clean[1:],
                    )
                    seg_tables.append(extracted_tbl)
                    all_tables.append(extracted_tbl)

            if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                img_counter += 1
                alt = getattr(shape, "name", None)
                ref = ExtractedImageRef(
                    page_or_slide=slide_num,
                    image_index=img_counter,
                    width=int(shape.width) if shape.width else None,
                    height=int(shape.height) if shape.height else None,
                    alt_text=alt,
                    description=f"Picture on slide {slide_num}",
                )
                seg_images.append(ref)
                all_images.append(ref)
            elif shape.shape_type == MSO_SHAPE_TYPE.GROUP:
                # Extract nested text inside grouped shapes
                group_texts: list[str] = []
                for sub in getattr(shape, "shapes", []):
                    if getattr(sub, "has_text_frame", False):
                        t = sub.text_frame.text.strip()
                        if t:
                            group_texts.append(t)
                if group_texts:
                    body_parts.append("\n".join(group_texts))
            elif shape.shape_type == MSO_SHAPE_TYPE.CHART:
                warnings.append(
                    f"Slide {slide_num} contains an embedded chart whose visual values are not fully extracted."
                )

        speaker_notes: str | None = None
        if slide.has_notes_slide:
            try:
                notes_tf = slide.notes_slide.notes_text_frame
                if notes_tf and notes_tf.text.strip():
                    speaker_notes = notes_tf.text.strip()
            except Exception as exc:
                logger.debug("Could not read notes on slide %s: %s", slide_num, exc)

        combined_slide_text = "\n\n".join(
            part for part in [title_text or "", *body_parts] if part
        ).strip()

        if not combined_slide_text and not speaker_notes and seg_images:
            warnings.append(
                f"Slide {slide_num} contains images without extractable text or speaker notes."
            )

        segments.append(
            ExtractedSegment(
                index=slide_num,
                label="slide",
                heading=title_text,
                text=combined_slide_text,
                speaker_notes=speaker_notes,
                headings=slide_headings,
                tables=seg_tables,
                image_refs=seg_images,
                word_count=len((combined_slide_text + " " + (speaker_notes or "")).split()),
            )
        )

    full_parts: list[str] = []
    for s in segments:
        chunk = f"--- Slide {s.index} ---\n{s.text}" if s.text else f"--- Slide {s.index} ---"
        if s.speaker_notes:
            chunk += f"\n[Speaker Notes]: {s.speaker_notes}"
        full_parts.append(chunk)
    full_text = "\n\n".join(full_parts).strip()

    return ExtractedDocument(
        source_id=source_id,
        source_name=path.name,
        source_type="pptx",
        source_path=str(path),
        title=str(metadata["title"]) if metadata.get("title") else path.stem,
        metadata=metadata,
        full_text=full_text,
        segments=segments,
        headings=all_headings,
        tables=all_tables,
        image_refs=all_images,
        warnings=warnings,
        chunk_count=len(segments),
    )
