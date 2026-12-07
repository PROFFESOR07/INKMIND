"""Authentic Handwriting Engine for InkMind 2.0."""

from inkmind.handwriting.glyph_svg import render_text_as_handwriting_svg_paths
from inkmind.handwriting.kinematics import (
    apply_sentence_kinematics_html,
    hand_drawn_arrow_svg,
    hand_drawn_underline_svg,
    render_handwriting_fragment,
)
from inkmind.handwriting.profiles import HANDWRITING_PROFILES, resolve_handwriting_style
from inkmind.handwriting.synthesis_backend import (
    HandwritingBackend,
    HttpSynthesisBackend,
    SynthesisResult,
    select_handwriting_backend,
)

__all__ = [
    "HANDWRITING_PROFILES",
    "HandwritingBackend",
    "HttpSynthesisBackend",
    "SynthesisResult",
    "apply_sentence_kinematics_html",
    "hand_drawn_arrow_svg",
    "hand_drawn_underline_svg",
    "render_handwriting_fragment",
    "render_text_as_handwriting_svg_paths",
    "resolve_handwriting_style",
    "select_handwriting_backend",
]
