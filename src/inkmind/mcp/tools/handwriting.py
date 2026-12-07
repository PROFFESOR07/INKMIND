"""MCP tool implementation: render_handwriting."""

from __future__ import annotations

from typing import Any

from inkmind.handwriting.kinematics import render_handwriting_fragment
from inkmind.handwriting.profiles import resolve_handwriting_style
from inkmind.schemas.visual import HandwritingStyle


def run_render_handwriting(
    text: str,
    *,
    handwriting_style: dict[str, Any] | str | None = None,
    role: str = "body",
    font_size_px: float = 22.0,
    max_width_px: float = 680.0,
    highlight_terms: list[str] | None = None,
) -> dict[str, Any]:
    """Render exact text into InkMind's configured handwritten SVG glyph paths and HTML flow."""
    parsed_style: HandwritingStyle | str | None = (
        HandwritingStyle.model_validate(handwriting_style)
        if isinstance(handwriting_style, dict)
        else handwriting_style
    )
    resolved = resolve_handwriting_style(parsed_style)
    return render_handwriting_fragment(
        text,
        resolved,
        role=role,
        font_size_px=font_size_px,
        max_width_px=max_width_px,
        highlight_terms=highlight_terms,
    )
