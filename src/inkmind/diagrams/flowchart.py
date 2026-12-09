"""Flowchart and process SVG diagram generator."""

from __future__ import annotations

from inkmind.diagrams.svg_utils import (
    get_diagram_palette,
    render_centered_text,
    rich_svg_text,
    sketch_rounded_rect,
    svg_header,
    wrap_lines,
)
from inkmind.schemas.diagram import Diagram, DiagramNodeShape


def render_flowchart_svg(diagram: Diagram, style: str | None = None) -> tuple[str, int, int]:
    """Render a clean, readable horizontal or multi-row flowchart SVG."""
    palette = get_diagram_palette(style)
    nodes = diagram.nodes
    if not nodes:
        width, height = 640, 200
        svg = svg_header(width, height, diagram.title, palette)
        svg += f'\n  <text x="320" y="120" text-anchor="middle" font-family="{palette.font_body}" font-size="16" fill="{palette.subtext_ink}">{rich_svg_text(diagram.concept)}</text>\n</svg>'
        return svg, width, height

    cols = min(4, max(1, len(nodes)))
    rows = (len(nodes) + cols - 1) // cols
    box_w = 152.0
    box_h = 68.0
    gap_x = 46.0
    gap_y = 64.0
    margin_x = 34.0
    top_y = 74.0

    width = int(max(680, margin_x * 2 + cols * box_w + (cols - 1) * gap_x))
    height = int(top_y + rows * box_h + max(0, rows - 1) * gap_y + 42)

    positions: dict[str, tuple[float, float]] = {}
    for idx, node in enumerate(nodes):
        row = idx // cols
        col = idx % cols
        # Snake layout on second row for natural reading flow
        if row % 2 == 1:
            col = cols - 1 - col
        x = margin_x + col * (box_w + gap_x)
        y = top_y + row * (box_h + gap_y)
        positions[node.id] = (x, y)

    parts = [svg_header(width, height, diagram.title, palette)]

    # Draw edges first so nodes cleanly sit above connectors
    edges = diagram.edges
    if not edges and len(nodes) > 1:
        # Auto-connect sequentially for linear process diagrams
        edges_to_draw = [(nodes[i].id, nodes[i + 1].id, "", "solid") for i in range(len(nodes) - 1)]
    else:
        edges_to_draw = [(e.source, e.target, e.label or "", e.style) for e in edges]

    for src_id, tgt_id, label, estyle in edges_to_draw:
        if src_id not in positions or tgt_id not in positions:
            continue
        sx, sy = positions[src_id]
        tx, ty = positions[tgt_id]
        scx, scy = sx + box_w / 2, sy + box_h / 2
        tcx, tcy = tx + box_w / 2, ty + box_h / 2

        dash = ' stroke-dasharray="6 4"' if estyle == "dashed" else ""
        # Check feedback loop going backwards or upward
        if ty < sy - 10 or (abs(ty - sy) < 10 and tx < sx and abs(sx - tx) > box_w + gap_x + 10):
            # Curved feedback loop below/above
            ctrl_y = max(sy, ty) + box_h + 34
            path_d = f"M {scx:.1f},{sy + box_h:.1f} Q {(scx + tcx)/2:.1f},{ctrl_y:.1f} {tcx:.1f},{ty + box_h:.1f}"
            lx, ly = (scx + tcx) / 2, ctrl_y - 12
        elif abs(ty - sy) < 10:
            # Horizontal neighbor
            if tx > sx:
                path_d = f"M {sx + box_w:.1f},{scy:.1f} L {tx - 3:.1f},{tcy:.1f}"
            else:
                path_d = f"M {sx:.1f},{scy:.1f} L {tx + box_w + 3:.1f},{tcy:.1f}"
            lx, ly = (scx + tcx) / 2, scy - 10
        else:
            # Vertical / diagonal step
            path_d = f"M {scx:.1f},{sy + box_h:.1f} C {scx:.1f},{(sy + box_h + ty)/2:.1f} {tcx:.1f},{(sy + box_h + ty)/2:.1f} {tcx:.1f},{ty - 3:.1f}"
            lx, ly = (scx + tcx) / 2 + 12, (sy + box_h + ty) / 2

        parts.append(
            f'  <path d="{path_d}" fill="none" stroke="{palette.accent_primary}" stroke-width="2.0"{dash} marker-end="url(#accent-arrow)"/>'
        )
        if label:
            parts.append(
                f'  <rect x="{lx - 38:.1f}" y="{ly - 11:.1f}" width="76" height="17" rx="5" fill="{palette.background}"/>'
                f'<text x="{lx:.1f}" y="{ly + 1:.1f}" text-anchor="middle" font-family="{palette.font_body}" font-size="11.5" fill="{palette.accent_primary}">{rich_svg_text(label[:18])}</text>'
            )

    # Draw nodes
    for node in nodes:
        x, y = positions[node.id]
        cx, cy = x + box_w / 2, y + box_h / 2
        stroke = palette.accent_primary if node.role == "primary" else (
            palette.accent_secondary if node.role == "accent" else palette.primary_ink
        )
        fill = palette.accent_highlight if node.role == "warning" else palette.node_fill

        if node.shape == DiagramNodeShape.DIAMOND:
            pts = f"{cx:.1f},{y:.1f} {x + box_w:.1f},{cy:.1f} {cx:.1f},{y + box_h:.1f} {x:.1f},{cy:.1f}"
            parts.append(
                f'  <polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="2.0" stroke-linejoin="round"/>'
            )
        else:
            rx = 30.0 if node.shape == DiagramNodeShape.PILL else 10.0
            parts.append(
                "  "
                + sketch_rounded_rect(
                    x,
                    y,
                    box_w,
                    box_h,
                    rx=rx,
                    fill=fill,
                    stroke=stroke,
                    stroke_width=2.1 if node.role == "primary" else 1.8,
                    seed=node.id,
                    hand_drawn=palette.hand_drawn,
                )
            )

        lines = wrap_lines(node.label, width=18, max_lines=2)
        parts.append(
            "  "
            + render_centered_text(
                cx,
                cy - (7 if node.sublabel else 0),
                lines,
                font_family=palette.font_body,
                font_size=13,
                fill=palette.primary_ink,
                line_height=15.0,
            )
        )
        if node.sublabel:
            parts.append(
                f'  <text x="{cx:.1f}" y="{y + box_h - 10:.1f}" text-anchor="middle" '
                f'font-family="{palette.font_mono}" font-size="10.5" fill="{palette.subtext_ink}">{rich_svg_text(node.sublabel[:22])}</text>'
            )

    parts.append("</svg>")
    return "\n".join(parts), width, height
