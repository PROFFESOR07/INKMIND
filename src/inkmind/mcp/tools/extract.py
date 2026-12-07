"""MCP tool implementation: extract_document."""

from __future__ import annotations

from typing import Any

from inkmind.config import InkMindSettings
from inkmind.extraction.base import extract_document


def run_extract_document(
    source: str,
    *,
    is_raw_text: bool = False,
    source_name: str | None = None,
    enable_ocr: bool | None = None,
    settings: InkMindSettings | None = None,
) -> dict[str, Any]:
    """Extract text, metadata, boundaries, headings, tables, images, and warnings from a source."""
    cfg = settings or InkMindSettings()
    doc = extract_document(
        source,
        is_raw_text=is_raw_text,
        source_name=source_name,
        enable_ocr=enable_ocr,
        settings=cfg,
    )
    return doc.model_dump(mode="json")
