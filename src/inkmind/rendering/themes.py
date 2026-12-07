"""InkMind 2.0 visual themes (with 1.0 backward-compatible aliases) and font resolution."""

from __future__ import annotations

import base64
from dataclasses import dataclass
from pathlib import Path

from inkmind.exceptions import RenderError
from inkmind.handwriting.profiles import resolve_handwriting_style
from inkmind.schemas.notebook import CustomThemeSpec, ThemeName
from inkmind.schemas.visual import HandwritingStyle

FONTS_DIR = Path(__file__).resolve().parent / "fonts"

FONT_FILE_MAP: dict[str, str] = {
    "Caveat": "Caveat.ttf",
    "Patrick Hand": "PatrickHand-Regular.ttf",
    "Kalam": "Kalam-Regular.ttf",
    "Kalam Bold": "Kalam-Bold.ttf",
    "Architects Daughter": "ArchitectsDaughter-Regular.ttf",
    "Inter": "Inter.ttf",
    "JetBrains Mono": "JetBrainsMono.ttf",
}


@dataclass(frozen=True)
class ThemeSpec:
    """Resolved visual theme specification with at most 4 primary ink/accent colors."""

    name: str
    display_name: str
    description: str
    background: str
    card_bg: str
    paper_line: str
    margin_line: str
    paper_pattern: str       # lined | grid | dot | sketch_paper | blank
    primary_ink: str
    muted_ink: str
    accent_primary: str      # e.g. blue annotations / headings
    accent_secondary: str    # e.g. green / teal / worked steps
    accent_highlight: str    # e.g. yellow highlighter sweep
    heading_font: str
    body_font: str
    annotation_font: str
    mono_font: str
    heading_style: str       # underlined | marker | boxed | clean
    annotation_style: str    # margin_callout | sticky | inline
    illustration_style: str = "pencil_sketch"


_CORE_THEMES: dict[ThemeName, ThemeSpec] = {
    ThemeName.ACADEMIC_SKETCHBOOK: ThemeSpec(
        name="academic_sketchbook",
        display_name="Academic Sketchbook",
        description="Natural black-ink handwriting, pencil sketches, yellow highlighter sweeps, blue margin annotations, and compact paper layouts.",
        background="#FCFBF7",
        card_bg="rgba(255, 255, 255, 0.78)",
        paper_line="#E7E2D4",
        margin_line="#E9A8A8",
        paper_pattern="lined",
        primary_ink="#1A202C",
        muted_ink="#4A5568",
        accent_primary="#1D4ED8",
        accent_secondary="#15803D",
        accent_highlight="#FEF08A",
        heading_font="Caveat",
        body_font="Patrick Hand",
        annotation_font="Caveat",
        mono_font="JetBrains Mono",
        heading_style="underlined",
        annotation_style="margin_callout",
        illustration_style="pencil_sketch",
    ),
    ThemeName.COLOURFUL_WHITEBOARD: ThemeSpec(
        name="colourful_whiteboard",
        display_name="Colourful Whiteboard",
        description="Marker-style writing, colourful hand-sketched diagrams, bold arrows, and crisp classroom whiteboard spreads.",
        background="#FFFFFF",
        card_bg="rgba(248, 250, 252, 0.85)",
        paper_line="#E2E8F0",
        margin_line="#CBD5E1",
        paper_pattern="blank",
        primary_ink="#111827",
        muted_ink="#374151",
        accent_primary="#DC2626",
        accent_secondary="#0284C7",
        accent_highlight="#FDE68A",
        heading_font="Kalam",
        body_font="Patrick Hand",
        annotation_font="Kalam",
        mono_font="JetBrains Mono",
        heading_style="marker",
        annotation_style="sticky",
        illustration_style="marker_diagram",
    ),
    ThemeName.ENGINEERING_JOURNAL: ThemeSpec(
        name="engineering_journal",
        display_name="Engineering Journal",
        description="Blueprint grid paper with technical handwriting, cross-sections, equations, and blue/black ink clarity.",
        background="#F8FAFC",
        card_bg="rgba(255, 255, 255, 0.82)",
        paper_line="#DBEAFE",
        margin_line="#93C5FD",
        paper_pattern="grid",
        primary_ink="#0F172A",
        muted_ink="#334155",
        accent_primary="#0369A1",
        accent_secondary="#0F766E",
        accent_highlight="#FEF3C7",
        heading_font="Architects Daughter",
        body_font="Patrick Hand",
        annotation_font="Architects Daughter",
        mono_font="JetBrains Mono",
        heading_style="boxed",
        annotation_style="margin_callout",
        illustration_style="technical_cross_section",
    ),
    ThemeName.ILLUSTRATED_SCIENCE_NOTEBOOK: ThemeSpec(
        name="illustrated_science_notebook",
        display_name="Illustrated Science Notebook",
        description="Warm archival science paper designed for detailed drawings, coloured pencil textures, and rich handwritten side notes.",
        background="#FDFBF2",
        card_bg="rgba(255, 253, 246, 0.86)",
        paper_line="#E5E0CE",
        margin_line="#B9D5CE",
        paper_pattern="sketch_paper",
        primary_ink="#1C2B2D",
        muted_ink="#4B5D5F",
        accent_primary="#0F766E",
        accent_secondary="#B45309",
        accent_highlight="#DCFCE7",
        heading_font="Caveat",
        body_font="Patrick Hand",
        annotation_font="Kalam",
        mono_font="JetBrains Mono",
        heading_style="underlined",
        annotation_style="margin_callout",
        illustration_style="colored_pencil",
    ),
    ThemeName.PERSONAL_STUDY_JOURNAL: ThemeSpec(
        name="personal_study_journal",
        display_name="Personal Study Journal",
        description="Informal personal handwriting, subtle doodles, warm ruled sheets, and relaxed margin annotations.",
        background="#FAF5EB",
        card_bg="rgba(255, 253, 248, 0.82)",
        paper_line="#E7DEC8",
        margin_line="#E5B9A8",
        paper_pattern="lined",
        primary_ink="#292524",
        muted_ink="#57534E",
        accent_primary="#B45309",
        accent_secondary="#1D4ED8",
        accent_highlight="#FDE68A",
        heading_font="Caveat",
        body_font="Patrick Hand",
        annotation_font="Caveat",
        mono_font="JetBrains Mono",
        heading_style="underlined",
        annotation_style="sticky",
        illustration_style="ink_and_wash",
    ),
}

# Expose full THEMES registry including backward-compatible 1.0 aliases
THEMES: dict[ThemeName, ThemeSpec] = {
    **_CORE_THEMES,
    ThemeName.MINIMAL_NOTEBOOK: _CORE_THEMES[ThemeName.ACADEMIC_SKETCHBOOK],
    ThemeName.WHITEBOARD_CLASSROOM: _CORE_THEMES[ThemeName.COLOURFUL_WHITEBOARD],
    ThemeName.ENGINEERING_NOTES: _CORE_THEMES[ThemeName.ENGINEERING_JOURNAL],
    ThemeName.VISUAL_MIND_MAP: _CORE_THEMES[ThemeName.ILLUSTRATED_SCIENCE_NOTEBOOK],
}

PRIMARY_V2_THEMES: dict[ThemeName, ThemeSpec] = _CORE_THEMES


def resolve_theme(
    theme_name: ThemeName | str,
    custom_spec: CustomThemeSpec | None = None,
    handwriting_style: HandwritingStyle | None = None,
) -> ThemeSpec:
    """Resolve a built-in 2.0/1.0 `ThemeName` or `CustomThemeSpec` into a `ThemeSpec`."""
    try:
        t_enum = theme_name if isinstance(theme_name, ThemeName) else ThemeName(str(theme_name).lower())
    except ValueError as exc:
        valid = ", ".join(t.value for t in ThemeName)
        raise RenderError(f"Unknown theme '{theme_name}'. Supported themes: {valid}.") from exc

    if t_enum == ThemeName.CUSTOM:
        spec = custom_spec or CustomThemeSpec()
        accents = list(spec.accent_colors)
        a1 = accents[0] if len(accents) >= 1 else "#1D4ED8"
        a2 = accents[1] if len(accents) >= 2 else "#15803D"
        a3 = spec.highlighter_color or (accents[2] if len(accents) >= 3 else "#FEF08A")
        hw = spec.handwriting_style or handwriting_style
        return ThemeSpec(
            name=spec.name or "custom",
            display_name="Custom Theme",
            description="User-defined InkMind visual theme.",
            background=spec.background,
            card_bg="rgba(255, 255, 255, 0.85)",
            paper_line="#E2E8F0",
            margin_line="#CBD5E1",
            paper_pattern=spec.paper_pattern,
            primary_ink=spec.pen_color or spec.primary_ink,
            muted_ink="#475569",
            accent_primary=a1,
            accent_secondary=a2,
            accent_highlight=a3,
            heading_font=hw.heading_font if hw else spec.heading_font,
            body_font=hw.body_font if hw else spec.body_font,
            annotation_font=hw.annotation_font if hw else spec.heading_font,
            mono_font=hw.mono_font if hw else spec.mono_font,
            heading_style=spec.heading_style,
            annotation_style=spec.annotation_style,
            illustration_style=spec.illustration_style,
        )

    base = THEMES[t_enum]
    if handwriting_style is not None:
        return ThemeSpec(
            name=base.name,
            display_name=base.display_name,
            description=base.description,
            background=base.background,
            card_bg=base.card_bg,
            paper_line=base.paper_line,
            margin_line=base.margin_line,
            paper_pattern=base.paper_pattern,
            primary_ink=handwriting_style.pen_color or base.primary_ink,
            muted_ink=base.muted_ink,
            accent_primary=handwriting_style.secondary_pen_color or base.accent_primary,
            accent_secondary=base.accent_secondary,
            accent_highlight=handwriting_style.highlighter_color or base.accent_highlight,
            heading_font=handwriting_style.heading_font,
            body_font=handwriting_style.body_font,
            annotation_font=handwriting_style.annotation_font,
            mono_font=handwriting_style.mono_font,
            heading_style=base.heading_style,
            annotation_style=base.annotation_style,
            illustration_style=base.illustration_style,
        )
    return base


def build_font_face_css(
    theme: ThemeSpec,
    *,
    embed_base64: bool = False,
    handwriting_style: HandwritingStyle | None = None,
) -> str:
    """Build CSS `@font-face` rules for the fonts required by `theme`."""
    hw = handwriting_style or resolve_handwriting_style()
    needed = list(
        dict.fromkeys([
            theme.heading_font,
            theme.body_font,
            theme.annotation_font,
            theme.mono_font,
            hw.heading_font,
            hw.body_font,
            "Inter",
        ])
    )
    rules: list[str] = []
    for family in needed:
        filename = FONT_FILE_MAP.get(family)
        if not filename:
            continue
        fpath = FONTS_DIR / filename
        if not fpath.exists():
            continue
        if embed_base64:
            b64 = base64.b64encode(fpath.read_bytes()).decode("ascii")
            src = f"url('data:font/ttf;base64,{b64}') format('truetype')"
        else:
            src = f"url('{fpath.as_uri()}') format('truetype')"
        rules.append(
            f"@font-face {{\n"
            f"  font-family: '{family}';\n"
            f"  src: {src};\n"
            f"  font-weight: 100 900;\n"
            f"  font-style: normal;\n"
            f"  font-display: swap;\n"
            f"}}"
        )
    if "Kalam" in needed and (FONTS_DIR / "Kalam-Bold.ttf").exists():
        bpath = FONTS_DIR / "Kalam-Bold.ttf"
        if embed_base64:
            src = f"url('data:font/ttf;base64,{base64.b64encode(bpath.read_bytes()).decode('ascii')}') format('truetype')"
        else:
            src = f"url('{bpath.as_uri()}') format('truetype')"
        rules.append(
            f"@font-face {{\n  font-family: 'Kalam';\n  src: {src};\n  font-weight: 700;\n  font-style: normal;\n}}"
        )
    return "\n".join(rules)
