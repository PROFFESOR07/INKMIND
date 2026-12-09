"""Radial Mind Map SVG generator."""

from __future__ import annotations

import math

from inkmind.diagrams.svg_utils import (
    get_diagram_palette,
    render_centered_text,
    rich_svg_text,
    sketch_rounded_rect,
    svg_header,
    wrap_lines,
)
from inkmind.schemas.diagram import Diagram


def render_mindmap_svg(diagram: Diagram, style: str | None = None) -> tuple[str, int, int]:
    """Render a radial branching mind map with curved Bezier branches and legible pills."""
    palette = get_diagram_palette(style)
    width, height = 780, 480
    cx, cy = width / 2.0, height / 2.0 + 18.0

    nodes = diagram.nodes
    center_label = diagram.concept
    branch_nodes = nodes

    # If the first node matches the central concept, treat remaining nodes as branches
    if nodes and nodes[0].label.lower() == diagram.concept.lower():
        center_label = nodes[0].label
        branch_nodes = nodes[1:]

    parts = [svg_header(width, height, diagram.title, palette)]
    branch_colors = [palette.accent_primary, palette.accent_secondary, palette.primary_ink]

    count = max(1, len(branch_nodes))
    rx_orbit = 250.0
    ry_orbit = 152.0
    node_w = 154.0
    node_h = 56.0

    for idx, node in enumerate(branch_nodes):
        angle = (2 * math.pi * idx / count) - math.pi / 2.0
        nx = cx + rx_orbit * math.cos(angle)
        ny = cy + ry_orbit * math.sin(angle)
        col = branch_colors[idx % len(branch_colors)]

        # Smooth organic branch curve from center hub outward
        ctrl_x = cx + (nx - cx) * 0.48
        ctrl_y = cy + (ny - cy) * 0.18
        parts.append(
            f'  <path d="M {cx:.1f},{cy:.1f} Q {ctrl_x:.1f},{ctrl_y:.1f} {nx:.1f},{ny:.1f}" '
            f'fill="none" stroke="{col}" stroke-width="2.6" stroke-linecap="round" opacity="0.85"/>'
        )

        bx = max(16.0, min(width - node_w - 16.0, nx - node_w / 2.0))
        by = max(56.0, min(height - node_h - 14.0, ny - node_h / 2.0))
        parts.append(
            "  "
            + sketch_rounded_rect(
                bx,
                by,
                node_w,
                node_h,
                rx=18.0,
                fill=palette.node_fill,
                stroke=col,
                stroke_width=2.0,
                seed=f"mm_{node.id}",
                hand_drawn=palette.hand_drawn,
            )
        )
        lines = wrap_lines(node.label, width=18, max_lines=2)
        parts.append(
            "  "
            + render_centered_text(
                bx + node_w / 2.0,
                by + node_h / 2.0 - (6 if node.sublabel else 0),
                lines,
                font_family=palette.font_body,
                font_size=13,
                fill=palette.primary_ink,
                line_height=15.0,
            )
        )
        if node.sublabel:
            parts.append(
                f'  <text x="{bx + node_w / 2.0:.1f}" y="{by + node_h - 8:.1f}" text-anchor="middle" '
                f'font-family="{palette.font_body}" font-size="11" fill="{palette.subtext_ink}">{rich_svg_text(node.sublabel[:22])}</text>'
            )

    # Central topic hub drawn last so branch ends tuck cleanly behind it
    hub_w, hub_h = 186.0, 74.0
    parts.append(
        "  "
        + sketch_rounded_rect(
            cx - hub_w / 2,
            cy - hub_h / 2,
            hub_w,
            hub_h,
            rx=24.0,
            fill=palette.accent_highlight if "FEF" in palette.accent_highlight or "FDE" in palette.accent_highlight else palette.node_fill,
            stroke=palette.accent_primary,
            stroke_width=2.8,
            seed="mindmap_center",
            hand_drawn=palette.hand_drawn,
        )
    )
    parts.append(
        "  "
        + render_centered_text(
            cx,
            cy,
            wrap_lines(center_label, width=18, max_lines=2),
            font_family=palette.font_heading,
            font_size=18,
            font_weight="700",
            fill=palette.primary_ink,
            line_height=19.0,
        )
    )

    parts.append("</svg>")
    return "\n".join(parts), width, height
