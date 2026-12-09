"""Comparison SVG diagram generator."""

from __future__ import annotations

from inkmind.diagrams.svg_utils import (
    get_diagram_palette,
    rich_svg_text,
    sketch_rounded_rect,
    svg_header,
    wrap_lines,
)
from inkmind.schemas.diagram import Diagram


def render_comparison_svg(diagram: Diagram, style: str | None = None) -> tuple[str, int, int]:
    """Render a side-by-side comparison card diagram (e.g., SGD vs Adam, Pre- vs Post-Money)."""
    palette = get_diagram_palette(style)
    nodes = diagram.nodes

    # Group nodes by `group` if set, otherwise split evenly into Left vs Right columns
    groups: dict[str, list] = {}
    for idx, n in enumerate(nodes):
        grp = n.group or ("Option A" if idx % 2 == 0 else "Option B")
        groups.setdefault(grp, []).append(n)

    if not groups:
        groups = {"Concept A": [], "Concept B": []}

    cols = list(groups.items())[:3]
    col_count = len(cols)
    col_w = 320.0 if col_count <= 2 else 226.0
    gap = 28.0
    max_items = max(1, max(len(items) for _, items in cols))
    card_h = 62.0 + max_items * 54.0 + 18.0
    width = int(max(720, 48 + col_count * col_w + (col_count - 1) * gap))
    height = int(max(280, 74 + card_h + 26))

    parts = [svg_header(width, height, diagram.title, palette)]
    col_colors = [palette.accent_primary, palette.accent_secondary, palette.primary_ink]

    start_x = (width - (col_count * col_w + (col_count - 1) * gap)) / 2.0
    for c_idx, (grp_name, items) in enumerate(cols):
        cx = start_x + c_idx * (col_w + gap)
        cy = 68.0
        col = col_colors[c_idx % len(col_colors)]
        parts.append(
            "  "
            + sketch_rounded_rect(
                cx,
                cy,
                col_w,
                card_h,
                rx=12.0,
                fill=palette.node_fill,
                stroke=col,
                stroke_width=2.2,
                seed=f"cmp_{c_idx}",
                hand_drawn=palette.hand_drawn,
            )
        )
        parts.append(
            f'  <rect x="{cx + 8:.1f}" y="{cy + 8:.1f}" width="{col_w - 16:.1f}" height="34" rx="8" fill="{col}" opacity="0.12"/>'
            f'<text x="{cx + col_w / 2:.1f}" y="{cy + 30:.1f}" text-anchor="middle" font-family="{palette.font_heading}" font-size="18" font-weight="700" fill="{col}">{rich_svg_text(grp_name)}</text>'
        )
        for r_idx, item in enumerate(items):
            iy = cy + 56.0 + r_idx * 54.0
            lines = wrap_lines(item.label, width=32 if col_count <= 2 else 22, max_lines=2)
            for l_idx, ln in enumerate(lines):
                parts.append(
                    f'  <text x="{cx + 22:.1f}" y="{iy + 14 + l_idx * 15:.1f}" font-family="{palette.font_body}" font-size="13" font-weight="600" fill="{palette.primary_ink}">• {rich_svg_text(ln) if l_idx == 0 else "  " + rich_svg_text(ln)}</text>'
                )
            if item.sublabel:
                parts.append(
                    f'  <text x="{cx + 30:.1f}" y="{iy + 42:.1f}" font-family="{palette.font_body}" font-size="11.5" fill="{palette.subtext_ink}">{rich_svg_text(item.sublabel[:40])}</text>'
                )

    parts.append("</svg>")
    return "\n".join(parts), width, height
