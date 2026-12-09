"""Mathematical expression helpers: rich-text re-exports and KaTeX asset loader."""

from __future__ import annotations

import base64
import re
from pathlib import Path

from inkmind.rich_text import (
    _LATEX_SYMBOLS,
    format_rich_text_html,
    format_rich_text_svg,
    latex_to_unicode,
    tokenize_rich_text_units,
)

__all__ = [
    "_LATEX_SYMBOLS",
    "format_rich_text_html",
    "format_rich_text_svg",
    "latex_to_unicode",
    "load_katex_inline_assets",
    "tokenize_rich_text_units",
]

ASSETS_DIR = Path(__file__).resolve().parent / "assets" / "katex"


def load_katex_inline_assets() -> tuple[str, str]:
    """Return `(katex_css_with_embedded_fonts, katex_js)` for offline self-contained HTML.

    Falls back to empty strings if the local KaTeX bundle is absent.
    """
    css_file = ASSETS_DIR / "katex.min.css"
    js_file = ASSETS_DIR / "katex.min.js"
    if not css_file.exists() or not js_file.exists():
        return "", ""

    css = css_file.read_text(encoding="utf-8")
    fonts_dir = ASSETS_DIR / "fonts"

    def _embed_font(match: re.Match[str]) -> str:
        rel = match.group(1)
        fpath = fonts_dir / Path(rel).name
        if not fpath.exists():
            return match.group(0)
        b64 = base64.b64encode(fpath.read_bytes()).decode("ascii")
        return f"url(data:font/woff2;base64,{b64})"

    inlined_css = re.sub(r"url\((fonts/[^)]+\.woff2)\)", _embed_font, css)
    js = js_file.read_text(encoding="utf-8")
    return inlined_css, js
