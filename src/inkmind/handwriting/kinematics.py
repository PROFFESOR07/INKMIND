"""Deterministic handwriting sentence-flow kinematics, underlines, highlights, arrows, and sketchy borders."""

from __future__ import annotations

import hashlib
import html
import re

from inkmind.handwriting.glyph_svg import render_text_as_handwriting_svg_paths
from inkmind.handwriting.synthesis_backend import HttpSynthesisBackend, select_handwriting_backend
from inkmind.rich_text import format_rich_text_html, tokenize_rich_text_units
from inkmind.schemas.visual import HandwritingBackendType, HandwritingStyle


def _det_norm(seed: str, idx: int) -> float:
    digest = hashlib.md5(f"{seed}:{idx}".encode()).digest()
    return (int.from_bytes(digest[:2], "big") / 65535.0) - 0.5


def hand_drawn_underline_svg(
    width: float = 220.0,
    *,
    color: str = "#2563EB",
    style: str = "wavy_pen",
    highlighter_color: str = "#FEF08A",
    seed: str = "ul",
) -> str:
    """Generate an organic hand-drawn SVG underline or highlighter sweep."""
    w = max(40.0, width)
    if style == "clean":
        return f'<svg class="hw-underline-svg" viewBox="0 0 {w:.0f} 10" preserveAspectRatio="none"><line x1="2" y1="5" x2="{w-2:.0f}" y2="5" stroke="{color}" stroke-width="2" stroke-linecap="round"/></svg>'
    if style == "marker_sweep":
        y1 = 5.0 + _det_norm(seed, 1) * 2.0
        y2 = 4.5 + _det_norm(seed, 2) * 2.0
        return (
            f'<svg class="hw-underline-svg" viewBox="0 0 {w:.0f} 12" preserveAspectRatio="none">'
            f'<path d="M 2,{y1:.1f} Q {w*0.5:.1f},{y1-2:.1f} {w-2:.1f},{y2:.1f}" '
            f'fill="none" stroke="{highlighter_color}" stroke-width="8" stroke-linecap="round" opacity="0.78"/>'
            f'<path d="M 3,{y1+2:.1f} Q {w*0.48:.1f},{y1+1:.1f} {w-4:.1f},{y2+2:.1f}" '
            f'fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round"/></svg>'
        )
    if style == "double_ink":
        return (
            f'<svg class="hw-underline-svg" viewBox="0 0 {w:.0f} 12" preserveAspectRatio="none">'
            f'<path d="M 2,4 Q {w*0.5:.1f},2.5 {w-2:.1f},4.2" fill="none" stroke="{color}" stroke-width="1.8" stroke-linecap="round"/>'
            f'<path d="M 4,8.2 Q {w*0.52:.1f},9.4 {w-3:.1f},7.8" fill="none" stroke="{color}" stroke-width="1.2" stroke-linecap="round"/></svg>'
        )
    # Default: wavy_pen
    segs = 6
    step = (w - 4.0) / segs
    pts = [f"M 2,{5.0 + _det_norm(seed, 0)*1.6:.1f}"]
    for i in range(segs):
        x1 = 2 + (i + 0.5) * step
        x2 = 2 + (i + 1.0) * step
        cy = 5.0 + _det_norm(seed, i + 10) * 3.2
        ey = 5.0 + _det_norm(seed, i + 20) * 1.8
        pts.append(f"Q {x1:.1f},{cy:.1f} {x2:.1f},{ey:.1f}")
    return (
        f'<svg class="hw-underline-svg" viewBox="0 0 {w:.0f} 10" preserveAspectRatio="none">'
        f'<path d="{" ".join(pts)}" fill="none" stroke="{color}" stroke-width="2.1" stroke-linecap="round"/></svg>'
    )


def hand_drawn_arrow_svg(
    direction: str = "right",
    *,
    color: str = "#1D4ED8",
    label: str | None = None,
    width: float | None = None,
    height: float | None = None,
    seed: str = "arr",
) -> str:
    """Generate a curved hand-sketched ink arrow pointing between text and visual annotations."""
    w = width if width is not None else (34.0 if direction == "down" else 76.0)
    h = height if height is not None else (28.0 if direction == "down" else 30.0)
    d_norm = _det_norm(seed, 1) * 3.5
    if direction == "left":
        path = f"M {w - 7:.1f},{h * 0.55:.1f} Q {w * 0.5:.1f},{h * 0.25 + d_norm:.1f} 9,{h * 0.5:.1f}"
        head = f"M 16,{h * 0.5 - 4.5:.1f} L 7,{h * 0.5:.1f} L 17,{h * 0.5 + 4.5:.1f}"
    elif direction == "down":
        path = f"M {w * 0.45:.1f},3 Q {w * 0.65 + d_norm:.1f},{h * 0.5:.1f} {w * 0.5:.1f},{h - 6:.1f}"
        head = f"M {w * 0.5 - 4.5:.1f},{h - 12:.1f} L {w * 0.5:.1f},{h - 4:.1f} L {w * 0.5 + 4.5:.1f},{h - 12:.1f}"
    else:
        path = f"M 5,{h * 0.55:.1f} Q {w * 0.5:.1f},{h * 0.22 + d_norm:.1f} {w - 9:.1f},{h * 0.5:.1f}"
        head = f"M {w - 16:.1f},{h * 0.5 - 4.5:.1f} L {w - 7:.1f},{h * 0.5:.1f} L {w - 17:.1f},{h * 0.5 + 4.5:.1f}"

    lbl_svg = ""
    if label:
        lbl_svg = (
            f'<text x="{w * 0.5:.1f}" y="{h * 0.22:.1f}" text-anchor="middle" '
            f'font-size="10.5" fill="{color}" font-style="italic">{html.escape(label[:26])}</text>'
        )

    return (
        f'<svg class="hw-arrow-svg" viewBox="0 0 {w:.0f} {h:.0f}" width="{w:.0f}" height="{h:.0f}" aria-hidden="true">'
        f'<path d="{path}" fill="none" stroke="{color}" stroke-width="1.9" stroke-linecap="round"/>'
        f'<path d="{head}" fill="none" stroke="{color}" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>'
        f"{lbl_svg}</svg>"
    )


def apply_sentence_kinematics_html(
    text: str,
    style: HandwritingStyle,
    *,
    highlight_terms: list[str] | None = None,
    seed: str = "sent",
    max_tokens: int = 160,
) -> str:
    """Render exact text as naturally flowing handwritten word spans with micro-kinematics.

    Preserves exact text content for selection, accessibility, and PDF extraction while
    adding subtle baseline variation, rotation micro-jitter, varied spacing, and pen
    highlights—so paragraphs read like real human writing rather than uniform computer type.
    """
    if not text or not text.strip():
        return ""

    backend = select_handwriting_backend(style)
    if backend == HandwritingBackendType.FONT_ONLY.value:
        return format_rich_text_html(text)

    if backend == HandwritingBackendType.EXTERNAL_SYNTHESIS.value and style.synthesis_endpoint:
        try:
            ext = HttpSynthesisBackend(style.synthesis_endpoint).synthesize_line(text, style)
            if ext.svg_snippet:
                return ext.svg_snippet
        except Exception:
            pass  # Graceful deterministic fallback below

    terms_lower = {t.lower().strip() for t in (highlight_terms or []) if len(t.strip()) >= 3}

    # Split into intact rich-text units keeping whitespace separation clean for PDF text extractors
    tokens = tokenize_rich_text_units(text.strip())
    out: list[str] = []
    word_idx = 0

    for tok in tokens:
        if not tok:
            continue
        if tok.isspace():
            out.append(" ")
            continue

        word_idx += 1
        escaped = format_rich_text_html(tok)
        clean_word = re.sub(r"[^a-z0-9-]", "", tok.lower())

        is_highlighted = bool(clean_word and any(clean_word == t or (len(t) > 4 and t in clean_word) for t in terms_lower))

        if word_idx > max_tokens or style.baseline_jitter_px == 0.0:
            if is_highlighted:
                out.append(f'<mark class="ink-highlight">{escaped}</mark>')
            else:
                out.append(escaped)
            continue

        dy = _det_norm(f"{seed}:dy", word_idx) * 2.0 * style.baseline_jitter_px
        rot = (style.slant_deg * 0.25) + _det_norm(f"{seed}:rot", word_idx) * 0.75
        ls = _det_norm(f"{seed}:ls", word_idx) * 2.0 * style.letter_spacing_jitter_em
        mr = _det_norm(f"{seed}:mr", word_idx) * 0.06

        span_style = (
            f"display:inline-block;"
            f"transform:translateY({dy:.2f}px) rotate({rot:.2f}deg);"
            f"letter-spacing:{ls:.4f}em;"
            f"margin-right:{mr:.3f}em;"
        )
        cls = "hw-word hw-highlight" if is_highlighted else "hw-word"
        out.append(f'<span class="{cls}" style="{span_style}">{escaped}</span>')

    return "".join(out)


def render_handwriting_fragment(
    text: str,
    style: HandwritingStyle,
    *,
    role: str = "body",
    output_mode: str = "html",
    font_size_px: float = 22.0,
    max_width_px: float = 680.0,
    highlight_terms: list[str] | None = None,
    seed: str = "hw",
) -> dict[str, object]:
    """Unified entry point for rendering exact text as handwritten HTML or glyph-path SVG."""
    backend = select_handwriting_backend(style)
    if backend == HandwritingBackendType.EXTERNAL_SYNTHESIS.value and style.synthesis_endpoint:
        try:
            ext = HttpSynthesisBackend(style.synthesis_endpoint).synthesize_line(text, style, role=role)
            if ext.svg_snippet:
                return {
                    "text": text,
                    "backend_used": ext.backend_used,
                    "is_ml_synthesized": True,
                    "svg": ext.svg_snippet,
                    "html": ext.svg_snippet,
                }
        except Exception:
            pass

    svg_str, w, h = render_text_as_handwriting_svg_paths(
        text,
        style,
        role=role,
        font_size_px=font_size_px,
        max_width_px=max_width_px,
        seed=seed,
    )
    html_str = apply_sentence_kinematics_html(
        text,
        style,
        highlight_terms=highlight_terms,
        seed=seed,
    )
    return {
        "text": text,
        "backend_used": backend,
        "is_ml_synthesized": False,
        "svg": svg_str,
        "svg_width": round(w, 1),
        "svg_height": round(h, 1),
        "html": html_str,
        "note": (
            "Rendered with deterministic baseline/spacing kinematics and fontTools glyph outlines "
            "(exact text preserved; no external neural handwriting synthesis server configured)."
        ),
    }
