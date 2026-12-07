"""Plain text and direct topic extraction module."""

from __future__ import annotations

import re
from pathlib import Path

from inkmind.exceptions import DocumentExtractionError
from inkmind.schemas.notebook import ExtractedDocument, ExtractedSegment

_NUMBERED_HEADING_RE = re.compile(r"^\s*(?:\d+(?:\.\d+)*[.)]\s+|Chapter\s+\d+[:.\s-]+)(.{3,90})$", re.IGNORECASE)


def _looks_like_heading(line: str, next_line: str = "") -> bool:
    stripped = line.strip()
    if not stripped or len(stripped) > 95:
        return False
    if set(next_line.strip()) in ({"="}, {"-"}) and len(next_line.strip()) >= 3:
        return True
    if _NUMBERED_HEADING_RE.match(stripped) and not stripped.endswith("."):
        return True
    if stripped.isupper() and 3 <= len(stripped) <= 70 and any(c.isalpha() for c in stripped):
        return True
    return False


def extract_plain_text(
    content: str,
    *,
    source_name: str = "topic_input.txt",
    source_id: str = "doc_1",
    source_type: str = "text",
    source_path: str | None = None,
    max_words_per_segment: int = 450,
) -> ExtractedDocument:
    """Extract logical sections and headings from plain text or directly supplied topics."""
    lines = content.splitlines()
    all_headings: list[str] = []
    segments: list[ExtractedSegment] = []

    cur_heading: str | None = None
    cur_lines: list[str] = []
    seg_idx = 1

    def flush() -> None:
        nonlocal seg_idx, cur_lines
        txt = "\n".join(cur_lines).strip()
        if txt:
            segments.append(
                ExtractedSegment(
                    index=seg_idx,
                    label="section" if cur_heading else "chunk",
                    heading=cur_heading,
                    text=txt,
                    headings=[cur_heading] if cur_heading else [],
                    word_count=len(txt.split()),
                )
            )
            seg_idx += 1
        cur_lines = []

    i = 0
    while i < len(lines):
        line = lines[i]
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        if _looks_like_heading(line, nxt):
            if cur_lines:
                flush()
            heading = line.strip()
            cur_heading = heading
            if heading not in all_headings:
                all_headings.append(heading)
            cur_lines.append(heading)
            if set(nxt.strip()) in ({"="}, {"-"}) and len(nxt.strip()) >= 3:
                i += 2
                continue
        else:
            cur_lines.append(line)
            if sum(len(item.split()) for item in cur_lines) >= max_words_per_segment and not line.strip():
                flush()
        i += 1
    flush()

    warnings: list[str] = []
    if not content.strip():
        warnings.append(f"Text input '{source_name}' is empty.")

    title = all_headings[0] if all_headings else Path(source_name).stem
    return ExtractedDocument(
        source_id=source_id,
        source_name=source_name,
        source_type=source_type,
        source_path=source_path,
        title=title,
        metadata={"char_count": len(content), "line_count": len(lines)},
        full_text=content.strip(),
        segments=segments,
        headings=all_headings,
        warnings=warnings,
        chunk_count=len(segments) or 1,
    )


def extract_text_file(path: Path, *, source_id: str = "doc_1") -> ExtractedDocument:
    """Read and extract a `.txt` file from disk."""
    if not path.exists() or not path.is_file():
        raise DocumentExtractionError(f"Text file not found: {path}")
    try:
        content = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        raise DocumentExtractionError(f"Failed to read text file '{path.name}': {exc}") from exc
    return extract_plain_text(
        content,
        source_name=path.name,
        source_id=source_id,
        source_type="text",
        source_path=str(path),
    )
