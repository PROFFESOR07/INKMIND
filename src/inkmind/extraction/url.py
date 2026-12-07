"""URL fetching and lightweight HTML-to-structured-text extraction."""

from __future__ import annotations

import html
import ipaddress
import re
import socket
import tempfile
from pathlib import Path
from urllib.parse import urlparse

import httpx

from inkmind.exceptions import DocumentExtractionError
from inkmind.extraction.markdown import extract_markdown_text
from inkmind.extraction.pdf import extract_pdf
from inkmind.extraction.text import extract_plain_text
from inkmind.schemas.notebook import ExtractedDocument, ExtractedTable

_TAG_STRIP_RE = re.compile(r"<(script|style|noscript|svg)[^>]*>.*?</\1>", re.IGNORECASE | re.DOTALL)
_HTML_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)
_HEADING_RE = re.compile(r"<h([1-4])[^>]*>(.*?)</h\1>", re.IGNORECASE | re.DOTALL)
_BLOCK_SPLIT_RE = re.compile(r"</(?:p|div|li|section|article|h[1-6]|tr|blockquote|pre)>", re.IGNORECASE)
_ANY_TAG_RE = re.compile(r"<[^>]+>")


def _is_safe_public_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise DocumentExtractionError(f"Unsupported URL scheme '{parsed.scheme}'. Use http or https.")
    host = parsed.hostname
    if not host:
        raise DocumentExtractionError(f"Invalid URL '{url}': missing hostname.")
    if host.lower() in {"localhost", "127.0.0.1", "::1"}:
        raise DocumentExtractionError("Access to localhost URLs is blocked for security.")
    try:
        infos = socket.getaddrinfo(host, None)
        for info in infos:
            ip = ipaddress.ip_address(info[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                raise DocumentExtractionError(
                    f"Access to private/internal IP address '{ip}' for '{host}' is blocked."
                )
    except socket.gaierror:
        # Let httpx report connection/DNS error naturally if unresolvable
        pass


def _html_to_text_and_headings(raw_html: str) -> tuple[str | None, list[str], str, list[ExtractedTable]]:
    cleaned = _TAG_STRIP_RE.sub("", raw_html)
    title_m = _HTML_TITLE_RE.search(cleaned)
    title = html.unescape(_ANY_TAG_RE.sub("", title_m.group(1))).strip() if title_m else None

    headings: list[str] = []
    for m in _HEADING_RE.finditer(cleaned):
        htext = html.unescape(_ANY_TAG_RE.sub("", m.group(2))).strip()
        htext = re.sub(r"\s+", " ", htext)
        if htext and htext not in headings:
            headings.append(htext)

    # Extract simple HTML tables
    tables: list[ExtractedTable] = []
    for tbl_m in re.finditer(r"<table[^>]*>(.*?)</table>", cleaned, re.IGNORECASE | re.DOTALL):
        rows: list[list[str]] = []
        for row_m in re.finditer(r"<tr[^>]*>(.*?)</tr>", tbl_m.group(1), re.IGNORECASE | re.DOTALL):
            cells = [
                re.sub(r"\s+", " ", html.unescape(_ANY_TAG_RE.sub("", c))).strip()
                for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row_m.group(1), re.IGNORECASE | re.DOTALL)
            ]
            if cells:
                rows.append(cells)
        if rows:
            tables.append(ExtractedTable(headers=rows[0], rows=rows[1:]))

    # Convert block breaks to newlines
    with_breaks = _BLOCK_SPLIT_RE.sub("\n", cleaned)
    plain = html.unescape(_ANY_TAG_RE.sub(" ", with_breaks))
    lines = [re.sub(r"\s+", " ", ln).strip() for ln in plain.splitlines()]
    text = "\n".join(ln for ln in lines if ln)
    return title, headings, text, tables


def extract_url(
    url: str,
    *,
    source_id: str = "doc_1",
    timeout_seconds: float = 20.0,
) -> ExtractedDocument:
    """Fetch a public HTTP/HTTPS URL and extract structured text/metadata."""
    _is_safe_public_url(url)
    try:
        with httpx.Client(timeout=timeout_seconds, follow_redirects=True) as client:
            resp = client.get(url, headers={"User-Agent": "InkMind/0.1 (+educational-notes)"})
            resp.raise_for_status()
    except httpx.HTTPError as exc:
        raise DocumentExtractionError(f"Failed to fetch URL '{url}': {exc}") from exc

    content_type = resp.headers.get("content-type", "").lower()
    if "application/pdf" in content_type or url.lower().endswith(".pdf"):
        with tempfile.NamedTemporaryFile(suffix=".pdf") as tmp:
            tmp.write(resp.content)
            tmp.flush()
            doc = extract_pdf(Path(tmp.name), source_id=source_id)
            doc.source_name = url
            doc.source_path = url
            doc.source_type = "url"
            return doc

    text_body = resp.text
    if "text/markdown" in content_type or url.lower().endswith(".md"):
        doc = extract_markdown_text(text_body, source_name=url, source_id=source_id, source_path=url)
        doc.source_type = "url"
        return doc

    if "text/html" in content_type or "<html" in text_body[:500].lower():
        title, headings, plain_text, tables = _html_to_text_and_headings(text_body)
        doc = extract_plain_text(
            plain_text,
            source_name=url,
            source_id=source_id,
            source_type="url",
            source_path=url,
        )
        doc.title = title or url
        doc.headings = headings or doc.headings
        doc.tables = tables
        doc.metadata["content_type"] = content_type
        return doc

    return extract_plain_text(
        text_body,
        source_name=url,
        source_id=source_id,
        source_type="url",
        source_path=url,
    )
