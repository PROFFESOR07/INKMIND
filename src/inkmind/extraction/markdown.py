"""Markdown extraction module using markdown-it-py."""

from __future__ import annotations

import re
from pathlib import Path

from markdown_it import MarkdownIt

from inkmind.exceptions import DocumentExtractionError
from inkmind.schemas.notebook import (
    ExtractedDocument,
    ExtractedImageRef,
    ExtractedSegment,
    ExtractedTable,
)

_IMAGE_RE = re.compile(r"!\[([^\]]*)\]\(([^)]+)\)")
_TABLE_SEP_RE = re.compile(r"^\s*\|?(?:\s*:?-+:?\s*\|)+\s*:?-+:?\s*\|?\s*$")


def _parse_pipe_tables(lines: list[str], segment_idx: int) -> list[ExtractedTable]:
    """Parse standard GitHub-flavored Markdown pipe tables."""
    tables: list[ExtractedTable] = []
    i = 0
    while i < len(lines) - 1:
        if "|" in lines[i] and _TABLE_SEP_RE.match(lines[i + 1]):
            header = [c.strip() for c in lines[i].strip().strip("|").split("|")]
            i += 2
            rows: list[list[str]] = []
            while i < len(lines) and "|" in lines[i] and lines[i].strip():
                row = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                rows.append(row)
                i += 1
            tables.append(ExtractedTable(page_or_slide=segment_idx, headers=header, rows=rows))
        else:
            i += 1
    return tables


def extract_markdown_text(
    content: str,
    *,
    source_name: str = "input.md",
    source_id: str = "doc_1",
    source_path: str | None = None,
) -> ExtractedDocument:
    """Extract headings, sections, tables, and image references from Markdown text."""
    md = MarkdownIt("commonmark")
    tokens = md.parse(content)

    all_headings: list[str] = []
    all_images: list[ExtractedImageRef] = []
    title: str | None = None

    for idx, tok in enumerate(tokens):
        if tok.type == "heading_open":
            if idx + 1 < len(tokens) and tokens[idx + 1].type == "inline":
                heading_txt = tokens[idx + 1].content.strip()
                if heading_txt:
                    if title is None and tok.tag == "h1":
                        title = heading_txt
                    if heading_txt not in all_headings:
                        all_headings.append(heading_txt)

    for img_idx, match in enumerate(_IMAGE_RE.finditer(content), start=1):
        alt, src = match.group(1).strip(), match.group(2).strip()
        all_images.append(
            ExtractedImageRef(
                image_index=img_idx,
                alt_text=alt or None,
                description=f"Markdown image reference: {src}",
            )
        )

    # Split into logical segments on H1/H2 boundaries
    raw_lines = content.splitlines()
    segments: list[ExtractedSegment] = []
    cur_heading: str | None = None
    cur_headings: list[str] = []
    cur_lines: list[str] = []
    all_tables: list[ExtractedTable] = []
    seg_idx = 1

    def flush() -> None:
        nonlocal seg_idx, cur_lines, cur_headings
        body = "\n".join(cur_lines).strip()
        if body:
            tables = _parse_pipe_tables(cur_lines, seg_idx)
            all_tables.extend(tables)
            segments.append(
                ExtractedSegment(
                    index=seg_idx,
                    label="section",
                    heading=cur_heading,
                    text=body,
                    headings=list(cur_headings),
                    tables=tables,
                    word_count=len(body.split()),
                )
            )
            seg_idx += 1
        cur_lines = []
        cur_headings = []

    for line in raw_lines:
        m = re.match(r"^(#{1,3})\s+(.+)$", line.strip())
        if m:
            level = len(m.group(1))
            htext = m.group(2).strip()
            if level <= 2 and cur_lines:
                flush()
            if level <= 2 or cur_heading is None:
                cur_heading = htext
            cur_headings.append(htext)
        cur_lines.append(line)
    flush()

    if segments and all_images:
        segments[0].image_refs = list(all_images)

    warnings: list[str] = []
    if not content.strip():
        warnings.append(f"Markdown source '{source_name}' is empty.")

    return ExtractedDocument(
        source_id=source_id,
        source_name=source_name,
        source_type="markdown",
        source_path=source_path,
        title=title or Path(source_name).stem,
        metadata={"heading_count": len(all_headings), "char_count": len(content)},
        full_text=content.strip(),
        segments=segments,
        headings=all_headings,
        tables=all_tables,
        image_refs=all_images,
        warnings=warnings,
        chunk_count=len(segments) or 1,
    )


def extract_markdown(path: Path, *, source_id: str = "doc_1") -> ExtractedDocument:
    """Read and extract a Markdown file from disk."""
    if not path.exists() or not path.is_file():
        raise DocumentExtractionError(f"Markdown file not found: {path}")
    try:
        content = path.read_text(encoding="utf-8", errors="replace")
    except OSError as exc:
        raise DocumentExtractionError(f"Failed to read Markdown file '{path.name}': {exc}") from exc
    return extract_markdown_text(
        content,
        source_name=path.name,
        source_id=source_id,
        source_path=str(path),
    )
