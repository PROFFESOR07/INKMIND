"""Coherent notebook-level handwriting writer profiles."""

from __future__ import annotations

from inkmind.schemas.notebook import ThemeName
from inkmind.schemas.visual import HandwritingBackendType, HandwritingStyle

HANDWRITING_PROFILES: dict[str, HandwritingStyle] = {
    "academic_ink": HandwritingStyle(
        profile="academic_ink",
        backend=HandwritingBackendType.LOCAL_KINEMATIC,
        heading_font="Caveat",
        body_font="Patrick Hand",
        annotation_font="Caveat",
        mono_font="JetBrains Mono",
        pen_color="#1A202C",
        secondary_pen_color="#1D4ED8",
        highlighter_color="#FEF08A",
        pen_thickness_px=1.0,
        baseline_jitter_px=0.85,
        letter_spacing_jitter_em=0.015,
        line_spacing_scale=1.02,
        slant_deg=-0.55,
        underline_style="wavy_pen",
        border_roughness=1.1,
    ),
    "colourful_marker": HandwritingStyle(
        profile="colourful_marker",
        backend=HandwritingBackendType.LOCAL_KINEMATIC,
        heading_font="Kalam",
        body_font="Patrick Hand",
        annotation_font="Kalam",
        mono_font="JetBrains Mono",
        pen_color="#111827",
        secondary_pen_color="#DC2626",
        highlighter_color="#FDE68A",
        pen_thickness_px=1.35,
        baseline_jitter_px=1.0,
        letter_spacing_jitter_em=0.018,
        line_spacing_scale=1.05,
        slant_deg=-0.8,
        underline_style="marker_sweep",
        border_roughness=1.3,
    ),
    "engineering_draft": HandwritingStyle(
        profile="engineering_draft",
        backend=HandwritingBackendType.LOCAL_KINEMATIC,
        heading_font="Architects Daughter",
        body_font="Patrick Hand",
        annotation_font="Architects Daughter",
        mono_font="JetBrains Mono",
        pen_color="#0F172A",
        secondary_pen_color="#0369A1",
        highlighter_color="#FEF3C7",
        pen_thickness_px=0.95,
        baseline_jitter_px=0.45,
        letter_spacing_jitter_em=0.01,
        line_spacing_scale=1.0,
        slant_deg=-0.25,
        underline_style="double_ink",
        border_roughness=0.65,
    ),
    "science_pen": HandwritingStyle(
        profile="science_pen",
        backend=HandwritingBackendType.LOCAL_KINEMATIC,
        heading_font="Caveat",
        body_font="Patrick Hand",
        annotation_font="Kalam",
        mono_font="JetBrains Mono",
        pen_color="#1C2B2D",
        secondary_pen_color="#0F766E",
        highlighter_color="#ECFCCB",
        pen_thickness_px=1.0,
        baseline_jitter_px=0.75,
        letter_spacing_jitter_em=0.014,
        line_spacing_scale=1.04,
        slant_deg=-0.45,
        underline_style="wavy_pen",
        border_roughness=1.0,
    ),
    "casual_journal": HandwritingStyle(
        profile="casual_journal",
        backend=HandwritingBackendType.LOCAL_KINEMATIC,
        heading_font="Caveat",
        body_font="Patrick Hand",
        annotation_font="Caveat",
        mono_font="JetBrains Mono",
        pen_color="#292524",
        secondary_pen_color="#B45309",
        highlighter_color="#FDE68A",
        pen_thickness_px=1.1,
        baseline_jitter_px=1.1,
        letter_spacing_jitter_em=0.02,
        line_spacing_scale=1.06,
        slant_deg=-0.9,
        underline_style="wavy_pen",
        border_roughness=1.35,
    ),
}

_THEME_TO_PROFILE: dict[ThemeName, str] = {
    ThemeName.ACADEMIC_SKETCHBOOK: "academic_ink",
    ThemeName.MINIMAL_NOTEBOOK: "academic_ink",
    ThemeName.COLOURFUL_WHITEBOARD: "colourful_marker",
    ThemeName.WHITEBOARD_CLASSROOM: "colourful_marker",
    ThemeName.ENGINEERING_JOURNAL: "engineering_draft",
    ThemeName.ENGINEERING_NOTES: "engineering_draft",
    ThemeName.ILLUSTRATED_SCIENCE_NOTEBOOK: "science_pen",
    ThemeName.VISUAL_MIND_MAP: "science_pen",
    ThemeName.PERSONAL_STUDY_JOURNAL: "casual_journal",
}


def resolve_handwriting_style(
    style: HandwritingStyle | str | None = None,
    *,
    theme: ThemeName | None = None,
) -> HandwritingStyle:
    """Resolve a coherent `HandwritingStyle` from profile name, custom spec, or theme."""
    if isinstance(style, HandwritingStyle):
        return style
    if isinstance(style, str) and style.strip():
        key = style.strip().lower()
        if key in HANDWRITING_PROFILES:
            return HANDWRITING_PROFILES[key]
    if theme is not None and theme in _THEME_TO_PROFILE:
        return HANDWRITING_PROFILES[_THEME_TO_PROFILE[theme]]
    return HANDWRITING_PROFILES["academic_ink"]
