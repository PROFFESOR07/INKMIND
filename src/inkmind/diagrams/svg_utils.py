"""Shared SVG primitives, deterministic hand-drawn paths, palettes, and XML helpers."""

from __future__ import annotations

import hashlib
import html
import textwrap
from dataclasses import dataclass

from inkmind.rich_text import format_rich_text_svg


@dataclass(frozen=True)
class DiagramPalette:
    """Color palette aligned with InkMind visual themes (max 4 ink/accent colors)."""

    background: str
    paper_line: str
    primary_ink: str
    accent_primary: str
    accent_secondary: str
    accent_highlight: str
    node_fill: str
    subtext_ink: str
    font_heading: str
    font_body: str
    font_mono: str
    hand_drawn: bool = True


_PALETTES: dict[str, DiagramPalette] = {
    "minimal_notebook": DiagramPalette(
        background="#FCFBF7",
        paper_line="#E6E1D6",
        primary_ink="#1E293B",
        accent_primary="#2563EB",
        accent_secondary="#15803D",
        accent_highlight="#FEF08A",
        node_fill="#FFFFFF",
        subtext_ink="#475569",
        font_heading="'Caveat', 'Patrick Hand', cursive, sans-serif",
        font_body="'Patrick Hand', 'Inter', sans-serif",
        font_mono="'JetBrains Mono', monospace",
        hand_drawn=True,
    ),
    "whiteboard_classroom": DiagramPalette(
        background="#FFFFFF",
        paper_line="#E2E8F0",
        primary_ink="#111827",
        accent_primary="#DC2626",
        accent_secondary="#0284C7",
        accent_highlight="#D97706",
        node_fill="#F8FAFC",
        subtext_ink="#374151",
        font_heading="'Kalam', 'Caveat', cursive, sans-serif",
        font_body="'Kalam', 'Inter', sans-serif",
        font_mono="'JetBrains Mono', monospace",
        hand_drawn=True,
    ),
    "engineering_notes": DiagramPalette(
        background="#F8FAFC",
        paper_line="#CBD5E1",
        primary_ink="#0F172A",
        accent_primary="#0369A1",
        accent_secondary="#0F766E",
        accent_highlight="#F59E0B",
        node_fill="#FFFFFF",
        subtext_ink="#334155",
        font_heading="'Architects Daughter', 'Inter', sans-serif",
        font_body="'Inter', sans-serif",
        font_mono="'JetBrains Mono', monospace",
        hand_drawn=False,
    ),
    "visual_mind_map": DiagramPalette(
        background="#FFFDF9",
        paper_line="#EDE9FE",
        primary_ink="#1E1B4B",
        accent_primary="#6D28D9",
        accent_secondary="#0D9488",
        accent_highlight="#F59E0B",
        node_fill="#FFFFFF",
        subtext_ink="#4C1D95",
        font_heading="'Caveat', 'Kalam', cursive, sans-serif",
        font_body="'Patrick Hand', 'Inter', sans-serif",
        font_mono="'JetBrains Mono', monospace",
        hand_drawn=True,
    ),
    "personal_study_journal": DiagramPalette(
        background="#FAF5EB",
        paper_line="#E7DEC8",
        primary_ink="#292524",
        accent_primary="#B45309",
        accent_secondary="#1D4ED8",
        accent_highlight="#FDE68A",
        node_fill="#FFFDF8",
        subtext_ink="#57534E",
        font_heading="'Caveat', cursive, sans-serif",
        font_body="'Patrick Hand', sans-serif",
        font_mono="'JetBrains Mono', monospace",
        hand_drawn=True,
    ),
}


def get_diagram_palette(style: str | None = None) -> DiagramPalette:
    if not style:
        return _PALETTES["minimal_notebook"]
    return _PALETTES.get(style.lower(), _PALETTES["minimal_notebook"])


def esc(text: str) -> str:
    """XML/SVG-escape text cleanly for XML attributes."""
    return html.escape(str(text), quote=True)


def rich_svg_text(text: str) -> str:
    """Format subscripts (`_`), superscripts (`^`), and inline TeX as SVG `<tspan>` tags."""
    return format_rich_text_svg(str(text))


def wrap_lines(text: str, width: int = 22, max_lines: int = 3) -> list[str]:
    """Wrap node/callout labels cleanly without overflowing box bounds."""
    lines = textwrap.wrap(text.strip(), width=width) or [""]
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1][: max(1, width - 1)].rstrip() + "…"
    return lines


def _jitter(seed_key: str, idx: int, scale: float = 1.2) -> float:
    digest = hashlib.md5(f"{seed_key}:{idx}".encode()).digest()
    val = int.from_bytes(digest[:2], "big") / 65535.0
    return (val - 0.5) * 2.0 * scale


def sketch_rounded_rect(
    x: float,
    y: float,
    w: float,
    h: float,
    *,
    rx: float = 10.0,
    fill: str = "#FFFFFF",
    stroke: str = "#1E293B",
    stroke_width: float = 2.0,
    seed: str = "rect",
    hand_drawn: bool = True,
) -> str:
    """Render either a subtle organic hand-drawn rounded box or crisp technical box."""
    if not hand_drawn:
        return (
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
            f'rx="{rx:.1f}" fill="{fill}" stroke="{stroke}" stroke-width="{stroke_width}"/>'
        )
    j1 = _jitter(seed, 1, 0.9)
    j2 = _jitter(seed, 2, 0.9)
    j3 = _jitter(seed, 3, 0.9)
    j4 = _jitter(seed, 4, 0.9)
    # Two-pass subtle notebook pen feel: crisp filled rect + slightly organic stroke
    base = (
        f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
        f'rx="{rx:.1f}" fill="{fill}" stroke="none"/>'
    )
    r = min(rx, w / 4, h / 4)
    path_d = (
        f"M {x + r:.1f},{y + j1:.1f} "
        f"Q {x + w / 2:.1f},{y + j2:.1f} {x + w - r:.1f},{y + j3:.1f} "
        f"Q {x + w:.1f},{y:.1f} {x + w + j4:.1f},{y + r:.1f} "
        f"L {x + w + j1:.1f},{y + h - r:.1f} "
        f"Q {x + w:.1f},{y + h:.1f} {x + w - r:.1f},{y + h + j2:.1f} "
        f"Q {x + w / 2:.1f},{y + h + j3:.1f} {x + r:.1f},{y + h + j4:.1f} "
        f"Q {x:.1f},{y + h:.1f} {x + j2:.1f},{y + h - r:.1f} "
        f"L {x + j3:.1f},{y + r:.1f} "
        f"Q {x:.1f},{y:.1f} {x + r:.1f},{y + j1:.1f} Z"
    )
    outline = f'<path d="{path_d}" fill="none" stroke="{stroke}" stroke-width="{stroke_width}" stroke-linecap="round" stroke-linejoin="round"/>'
    return base + outline


def svg_header(width: int, height: int, title: str, palette: DiagramPalette) -> str:
    """Build deterministic SVG root + defs (arrow markers) + subtle canvas frame."""
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{esc(title)}">
  <defs>
    <marker id="ink-arrow" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="{palette.primary_ink}"/>
    </marker>
    <marker id="accent-arrow" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="{palette.accent_primary}"/>
    </marker>
    <marker id="green-arrow" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 1 1.5 L 9 5 L 1 8.5 z" fill="{palette.accent_secondary}"/>
    </marker>
  </defs>
  <rect x="1" y="1" width="{width - 2}" height="{height - 2}" rx="12" fill="{palette.background}" stroke="{palette.paper_line}" stroke-width="1.5"/>
  <text x="24" y="34" font-family="{palette.font_heading}" font-size="22" font-weight="700" fill="{palette.primary_ink}">{rich_svg_text(title)}</text>
  <line x1="24" y1="44" x2="{width - 24}" y2="44" stroke="{palette.paper_line}" stroke-width="1.2" stroke-dasharray="5 4"/>'''


def render_centered_text(
    cx: float,
    cy: float,
    lines: list[str],
    *,
    font_family: str,
    font_size: int | float = 14,
    fill: str = "#1E293B",
    font_weight: str = "600",
    line_height: float = 17.0,
) -> str:
    """Render vertically centered multi-line SVG text."""
    start_y = cy - ((len(lines) - 1) * line_height) / 2.0 + font_size * 0.35
    parts: list[str] = []
    for idx, line in enumerate(lines):
        y = start_y + idx * line_height
        parts.append(
            f'<text x="{cx:.1f}" y="{y:.1f}" text-anchor="middle" '
            f'font-family="{font_family}" font-size="{font_size}" font-weight="{font_weight}" fill="{fill}">{rich_svg_text(line)}</text>'
        )
    return "\n  ".join(parts)
