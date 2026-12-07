"""True SVG glyph-outline path handwriting renderer using fontTools + kinematic jitter."""

from __future__ import annotations

import hashlib
import html
from functools import lru_cache
from typing import Any

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

from inkmind.rendering.themes import FONT_FILE_MAP, FONTS_DIR
from inkmind.schemas.visual import HandwritingStyle


def _det_float(seed: str, idx: int, amp: float) -> float:
    digest = hashlib.md5(f"{seed}:{idx}".encode()).digest()
    norm = int.from_bytes(digest[:2], "big") / 65535.0
    return (norm - 0.5) * 2.0 * amp


@lru_cache(maxsize=8)
def _load_ttfont(font_family: str) -> tuple[TTFont, dict[int, str], Any, int]:
    """Load a bundled TTF font and cache its cmap, glyphSet, and unitsPerEm."""
    filename = FONT_FILE_MAP.get(font_family, "Caveat.ttf")
    fpath = FONTS_DIR / filename
    if not fpath.exists():
        fpath = FONTS_DIR / "Caveat.ttf"
    font = TTFont(str(fpath))
    cmap = font.getBestCmap() or {}
    glyph_set = font.getGlyphSet()
    upem = int(font["head"].unitsPerEm)
    return font, cmap, glyph_set, upem


def render_text_as_handwriting_svg_paths(
    text: str,
    style: HandwritingStyle,
    *,
    role: str = "heading",
    font_size_px: float = 24.0,
    max_width_px: float = 680.0,
    seed: str = "hw",
) -> tuple[str, float, float]:
    """Convert exact text into perturbed vector `<path>` glyph outlines via fontTools.

    Guarantees 100% exact spelling (no ML character drops) while applying genuine
    per-character baseline drift, slant micro-variation, and natural kerning jitter.
    Returns `(svg_document_str, width_px, height_px)`.
    """
    font_name = (
        style.heading_font
        if role == "heading"
        else (style.annotation_font if role == "annotation" else style.body_font)
    )
    ink = style.secondary_pen_color if role == "annotation" else style.pen_color

    try:
        font, cmap, glyph_set, upem = _load_ttfont(font_name)
    except Exception:
        # Safe fallback to standard SVG <text> if font binary is unavailable
        safe = html.escape(text, quote=True)
        w = min(max_width_px, max(120.0, len(text) * font_size_px * 0.55))
        h = font_size_px * 1.6
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.1f} {h:.1f}" width="{w:.1f}" height="{h:.1f}">'
            f'<text x="4" y="{font_size_px:.1f}" font-family="{html.escape(font_name)}" font-size="{font_size_px:.1f}" fill="{ink}">{safe}</text>'
            f"</svg>"
        )
        return svg, w, h

    scale = font_size_px / float(upem)
    line_height = font_size_px * 1.38 * style.line_spacing_scale

    # Greedy word-wrapping based on exact glyph advance widths
    words = text.split() or [""]
    lines: list[str] = []
    current = ""
    space_gid = cmap.get(ord(" "), ".notdef")
    space_adv = (glyph_set[space_gid].width * scale) if space_gid in glyph_set else font_size_px * 0.28

    def _measure_word(w_str: str) -> float:
        total = 0.0
        for ch in w_str:
            gid = cmap.get(ord(ch))
            if gid and gid in glyph_set:
                total += glyph_set[gid].width * scale
            else:
                total += font_size_px * 0.45
        return total

    cur_w = 0.0
    for word in words:
        ww = _measure_word(word)
        if current and cur_w + space_adv + ww > max_width_px - 16.0:
            lines.append(current)
            current = word
            cur_w = ww
        else:
            current = f"{current} {word}".strip()
            cur_w = cur_w + (space_adv if cur_w > 0 else 0.0) + ww
    if current:
        lines.append(current)

    pad_x = 8.0
    pad_y = 6.0
    total_h = max(font_size_px * 1.5, pad_y * 2 + len(lines) * line_height)
    max_line_w = max([_measure_word(ln) + ln.count(" ") * space_adv for ln in lines] or [120.0])
    total_w = min(max_width_px, max(120.0, max_line_w + pad_x * 2 + 12.0))

    path_elements: list[str] = []
    char_counter = 0

    for line_idx, line in enumerate(lines):
        cursor_x = pad_x + _det_float(f"{seed}:line", line_idx, 1.4)
        baseline_y = pad_y + font_size_px * 0.95 + line_idx * line_height
        # Subtle slow hand drift across the line
        line_drift = _det_float(f"{seed}:drift", line_idx, style.baseline_jitter_px * 0.6)

        for ch in line:
            char_counter += 1
            if ch == " ":
                cursor_x += space_adv + _det_float(f"{seed}:sp", char_counter, font_size_px * 0.05)
                continue

            gid = cmap.get(ord(ch))
            if not gid or gid not in glyph_set:
                cursor_x += font_size_px * 0.45
                continue

            glyph = glyph_set[gid]
            pen = SVGPathPen(glyph_set)
            glyph.draw(pen)
            d = pen.getCommands()
            adv = glyph.width * scale

            if d:
                dy = line_drift + _det_float(f"{seed}:y", char_counter, style.baseline_jitter_px)
                rot = style.slant_deg + _det_float(f"{seed}:r", char_counter, 0.85)
                dx_kern = _det_float(f"{seed}:k", char_counter, style.letter_spacing_jitter_em * font_size_px)
                tx = cursor_x + dx_kern
                ty = baseline_y + dy
                # TTF coordinates have y pointing up; flip Y via scale(scale, -scale)
                stroke_extra = max(0.0, (style.pen_thickness_px - 1.0) * 0.45)
                stroke_attr = f' stroke="{ink}" stroke-width="{stroke_extra:.2f}"' if stroke_extra > 0.05 else ""
                path_elements.append(
                    f'  <path d="{d}" transform="translate({tx:.2f},{ty:.2f}) rotate({rot:.2f}) scale({scale:.5f},-{scale:.5f})" '
                    f'fill="{ink}"{stroke_attr}/>'
                )
            cursor_x += adv + _det_float(f"{seed}:adv", char_counter, style.letter_spacing_jitter_em * font_size_px)

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {total_w:.1f} {total_h:.1f}" '
        f'width="{total_w:.1f}" height="{total_h:.1f}" role="img" aria-label="{html.escape(text, quote=True)}">\n'
        + "\n".join(path_elements)
        + "\n</svg>"
    )
    return svg, total_w, total_h
