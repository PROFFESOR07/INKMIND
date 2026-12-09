"""Timeline SVG diagram generator."""

from __future__ import annotations

from inkmind.diagrams.svg_utils import (
    get_diagram_palette,
    render_centered_text,
    rich_svg_text,
    sketch_rounded_rect,
    svg_header,
    wrap_lines,
)
from inkmind.schemas.diagram import Diagram


def render_timeline_svg(diagram: Diagram, style: str | None = None) -> tuple[str, int, int]:
    """Render an alternating-track horizontal timeline for chronological or multi-step progressions."""
    palette = get_diagram_palette(style)
    nodes = diagram.nodes
    n_count = max(1, len(nodes))
    step_x = 160.0
    width = int(max(720, 80 + n_count * step_x))
    height = 340
    spine_y = 185.0

    parts = [svg_header(width, height, diagram.title, palette)]
    parts.append(
        f'  <line x1="42" y1="{spine_y:.1f}" x2="{width - 42}" y2="{spine_y:.1f}" '
        f'stroke="{palette.accent_primary}" stroke-width="3.0" marker-end="url(#accent-arrow)"/>'
    )

    for idx, node in enumerate(nodes):
        cx = 90.0 + idx * step_x
        above = idx % 2 == 0
        box_w, box_h = 144.0, 74.0
        bx = cx - box_w / 2.0
        by = spine_y - 102.0 if above else spine_y + 28.0
        conn_y1 = spine_y
        conn_y2 = by + box_h if above else by

        parts.append(
            f'  <line x1="{cx:.1f}" y1="{conn_y1:.1f}" x2="{cx:.1f}" y2="{conn_y2:.1f}" '
            f'stroke="{palette.primary_ink}" stroke-width="1.6" stroke-dasharray="4 3"/>'
        )
        parts.append(
            f'  <circle cx="{cx:.1f}" cy="{spine_y:.1f}" r="8" fill="{palette.node_fill}" stroke="{palette.accent_primary}" stroke-width="2.5"/>'
        )
        parts.append(
            f'  <text x="{cx:.1f}" y="{spine_y + 4:.1f}" text-anchor="middle" font-family="{palette.font_mono}" font-size="10" font-weight="700" fill="{palette.primary_ink}">{idx + 1}</text>'
        )

        parts.append(
            "  "
            + sketch_rounded_rect(
                bx,
                by,
                box_w,
                box_h,
                rx=10.0,
                fill=palette.node_fill,
                stroke=palette.accent_secondary if not above else palette.accent_primary,
                stroke_width=1.9,
                seed=f"tl_{node.id}",
                hand_drawn=palette.hand_drawn,
            )
        )
        parts.append(
            "  "
            + render_centered_text(
                cx,
                by + box_h / 2.0 - (7 if node.sublabel else 0),
                wrap_lines(node.label, width=18, max_lines=2),
                font_family=palette.font_body,
                font_size=12.5,
                fill=palette.primary_ink,
                line_height=14.5,
            )
        )
        if node.sublabel:
            parts.append(
                f'  <text x="{cx:.1f}" y="{by + box_h - 8:.1f}" text-anchor="middle" '
                f'font-family="{palette.font_mono}" font-size="10.5" fill="{palette.subtext_ink}">{rich_svg_text(node.sublabel[:20])}</text>'
            )

    parts.append("</svg>")
    return "\n".join(parts), width, height
