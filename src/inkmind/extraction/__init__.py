"""Document extraction subpackage for InkMind."""

from inkmind.extraction.base import (
    SUPPORTED_EXTENSIONS,
    chunk_document,
    extract_document,
    extract_multiple,
)
from inkmind.extraction.docx import extract_docx
from inkmind.extraction.markdown import extract_markdown, extract_markdown_text
from inkmind.extraction.ocr import is_ocr_available, ocr_image
from inkmind.extraction.pdf import extract_pdf
from inkmind.extraction.pptx import extract_pptx
from inkmind.extraction.text import extract_plain_text, extract_text_file
from inkmind.extraction.url import extract_url

__all__ = [
    "SUPPORTED_EXTENSIONS",
    "chunk_document",
    "extract_document",
    "extract_docx",
    "extract_markdown",
    "extract_markdown_text",
    "extract_multiple",
    "extract_pdf",
    "extract_plain_text",
    "extract_pptx",
    "extract_text_file",
    "extract_url",
    "is_ocr_available",
    "ocr_image",
]
