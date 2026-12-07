"""Optional local OCR fallback using Tesseract (via pytesseract)."""

from __future__ import annotations

import logging
import shutil
from pathlib import Path
from typing import Any

logger = logging.getLogger("inkmind.extraction.ocr")


def is_ocr_available(tesseract_cmd: str = "tesseract") -> bool:
    """Return True if both pytesseract and the tesseract binary are available."""
    try:
        import pytesseract  # noqa: F401
    except ImportError:
        return False
    return shutil.which(tesseract_cmd) is not None or Path(tesseract_cmd).exists()


def ocr_image(image: Any, tesseract_cmd: str = "tesseract", lang: str = "eng") -> tuple[str, str | None]:
    """Run OCR on a PIL Image. Returns `(extracted_text, warning_or_none)`."""
    try:
        import pytesseract
    except ImportError:
        return "", "pytesseract is not installed; install `inkmind[ocr]` for scanned PDF OCR."

    if shutil.which(tesseract_cmd) is None and not Path(tesseract_cmd).exists():
        return "", f"Tesseract executable '{tesseract_cmd}' was not found on PATH."

    try:
        pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
        text = pytesseract.image_to_string(image, lang=lang)
        return text.strip(), None
    except Exception as exc:  # pragma: no cover - runtime binary errors
        logger.warning("OCR failed: %s", exc)
        return "", f"OCR execution failed: {exc}"
