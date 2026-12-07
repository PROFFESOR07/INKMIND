"""Unified document extraction dispatcher and large-document chunking."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from pathlib import Path

from inkmind.config import InkMindSettings, validate_path_within_roots
from inkmind.exceptions import DocumentExtractionError
from inkmind.extraction.docx import extract_docx
from inkmind.extraction.markdown import extract_markdown, extract_markdown_text
from inkmind.extraction.pdf import extract_pdf
from inkmind.extraction.pptx import extract_pptx
from inkmind.extraction.text import extract_plain_text, extract_text_file
from inkmind.extraction.url import extract_url
from inkmind.schemas.notebook import ExtractedDocument, ExtractedSegment

SUPPORTED_EXTENSIONS = {".pdf", ".pptx", ".docx", ".md", ".markdown", ".txt"}


def extract_document(
    source: str | Path,
    *,
    source_id: str = "doc_1",
    is_raw_text: bool = False,
    source_name: str | None = None,
    enable_ocr: bool | None = None,
    allowed_roots: Iterable[Path] | None = None,
    settings: InkMindSettings | None = None,
) -> ExtractedDocument:
    """Extract content from a file path, URL, or raw text/topic string.

    Local file access is strictly sandboxed to `allowed_roots` (or `settings.allowed_read_roots()`).
    """
    cfg = settings or InkMindSettings()
    ocr_flag = cfg.ocr_enabled if enable_ocr is None else enable_ocr

    if is_raw_text:
        text_str = str(source)
        # Detect if raw text looks like Markdown
        if "#" in text_str and ("\n#" in text_str or text_str.lstrip().startswith("#")):
            return extract_markdown_text(
                text_str,
                source_name=source_name or "direct_markdown.md",
                source_id=source_id,
            )
        return extract_plain_text(
            text_str,
            source_name=source_name or "direct_topic.txt",
            source_id=source_id,
            source_type="topic",
        )

    source_str = str(source).strip()
    if source_str.startswith(("http://", "https://")):
        return extract_url(source_str, source_id=source_id)

    roots = list(allowed_roots) if allowed_roots is not None else cfg.allowed_read_roots()
    safe_path = validate_path_within_roots(source_str, roots, must_exist=True)
    ext = safe_path.suffix.lower()

    if ext == ".pdf":
        return extract_pdf(
            safe_path,
            source_id=source_id,
            enable_ocr=ocr_flag,
            tesseract_cmd=cfg.tesseract_cmd,
        )
    if ext == ".pptx":
        return extract_pptx(safe_path, source_id=source_id)
    if ext == ".docx":
        return extract_docx(safe_path, source_id=source_id)
    if ext in {".md", ".markdown"}:
        return extract_markdown(safe_path, source_id=source_id)
    if ext == ".txt":
        return extract_text_file(safe_path, source_id=source_id)

    raise DocumentExtractionError(
        f"Unsupported document extension '{ext}' for '{safe_path.name}'. "
        f"Supported extensions: {', '.join(sorted(SUPPORTED_EXTENSIONS))}."
    )


def extract_multiple(
    sources: Sequence[str | Path],
    *,
    enable_ocr: bool | None = None,
    allowed_roots: Iterable[Path] | None = None,
    settings: InkMindSettings | None = None,
) -> list[ExtractedDocument]:
    """Extract multiple heterogeneous sources in order, preserving distinct source IDs."""
    docs: list[ExtractedDocument] = []
    for idx, src in enumerate(sources, start=1):
        docs.append(
            extract_document(
                src,
                source_id=f"doc_{idx}",
                enable_ocr=enable_ocr,
                allowed_roots=allowed_roots,
                settings=settings,
            )
        )
    return docs


def chunk_document(
    document: ExtractedDocument,
    *,
    max_words_per_chunk: int = 1200,
) -> list[list[ExtractedSegment]]:
    """Group extracted segments into bounded chunks for hierarchical processing of large documents."""
    if not document.segments:
        return []

    chunks: list[list[ExtractedSegment]] = []
    current_chunk: list[ExtractedSegment] = []
    current_words = 0

    for seg in document.segments:
        seg_words = max(1, seg.word_count or len(seg.text.split()))
        if current_chunk and current_words + seg_words > max_words_per_chunk:
            chunks.append(current_chunk)
            current_chunk = []
            current_words = 0
        current_chunk.append(seg)
        current_words += seg_words

    if current_chunk:
        chunks.append(current_chunk)
    return chunks
