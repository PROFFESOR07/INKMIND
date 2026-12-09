"""Concept Map SVG diagram generator showing directed semantic relationships."""

from __future__ import annotations

from collections import defaultdict, deque

from inkmind.diagrams.svg_utils import (
    get_diagram_palette,
    render_centered_text,
    rich_svg_text,
    sketch_rounded_rect,
    svg_header,
    wrap_lines,
)
from inkmind.schemas.diagram import Diagram


def render_concept_map_svg(diagram: Diagram, style: str | None = None) -> tuple[str, int, int]:
    """Render a tiered concept network with labeled relationship arrows."""
    palette = get_diagram_palette(style)
    nodes = diagram.nodes
    edges = diagram.edges

    if not nodes:
        width, height = 640, 200
        svg = svg_header(width, height, diagram.title, palette)
        svg += f'\n  <text x="320" y="120" text-anchor="middle" font-family="{palette.font_body}" font-size="16" fill="{palette.subtext_ink}">{rich_svg_text(diagram.concept)}</text>\n</svg>'
        return svg, width, height

    # Assign hierarchical tiers via BFS from nodes with indegree 0
    indegree: dict[str, int] = {n.id: 0 for n in nodes}
    adj: dict[str, list[str]] = defaultdict(list)
    for e in edges:
        if e.source in indegree and e.target in indegree and e.source != e.target:
            adj[e.source].append(e.target)
            indegree[e.target] += 1

    tier: dict[str, int] = {}
    q = deque([nid for nid, deg in indegree.items() if deg == 0])
    if not q:
        q.append(nodes[0].id)
    for nid in q:
        tier[nid] = 0

    while q:
        curr = q.popleft()
        for nxt in adj[curr]:
            if nxt not in tier:
                tier[nxt] = min(3, tier[curr] + 1)
                q.append(nxt)

    for idx, n in enumerate(nodes):
        tier.setdefault(n.id, min(3, idx // 3))

    tiers: dict[int, list] = defaultdict(list)
    for n in nodes:
        tiers[tier[n.id]].append(n)

    num_tiers = max(tiers.keys()) + 1
    max_per_tier = max(len(v) for v in tiers.values())

    box_w = 166.0
    box_h = 62.0
    gap_x = 38.0
    gap_y = 66.0
    width = int(max(720, max_per_tier * box_w + max(0, max_per_tier - 1) * gap_x + 64))
    height = int(76 + num_tiers * box_h + max(0, num_tiers - 1) * gap_y + 44)

    positions: dict[str, tuple[float, float]] = {}
    for t_idx in sorted(tiers.keys()):
        row_nodes = tiers[t_idx]
        total_w = len(row_nodes) * box_w + max(0, len(row_nodes) - 1) * gap_x
        start_x = (width - total_w) / 2.0
        y = 74.0 + t_idx * (box_h + gap_y)
        for c_idx, n in enumerate(row_nodes):
            positions[n.id] = (start_x + c_idx * (box_w + gap_x), y)

    parts = [svg_header(width, height, diagram.title, palette)]

    for idx, e in enumerate(edges):
        if e.source not in positions or e.target not in positions:
            continue
        sx, sy = positions[e.source]
        tx, ty = positions[e.target]
        scx, scy = sx + box_w / 2.0, sy + box_h / 2.0
        tcx, tcy = tx + box_w / 2.0, ty + box_h / 2.0

        # Anchor cleanly to top/bottom or left/right edges
        if abs(ty - sy) < 12:
            # Same row: arc above or below
            x1, y1 = (sx + box_w, scy) if tx > sx else (sx, scy)
            x2, y2 = (tx, tcy) if tx > sx else (tx + box_w, tcy)
            ctrl_y = scy - 42 if idx % 2 == 0 else scy + 42
            path_d = f"M {x1:.1f},{y1:.1f} Q {(x1 + x2)/2:.1f},{ctrl_y:.1f} {x2:.1f},{y2:.1f}"
            lx, ly = (x1 + x2) / 2.0, (y1 + y2 + ctrl_y) / 3.0 + (2 if idx % 2 == 0 else 6)
        else:
            y1 = sy + box_h if ty > sy else sy
            y2 = ty - 3 if ty > sy else ty + box_h + 3
            mid_y = (y1 + y2) / 2.0
            curve_offset = ((idx % 3) - 1) * 18.0
            path_d = f"M {scx:.1f},{y1:.1f} C {scx + curve_offset:.1f},{mid_y:.1f} {tcx + curve_offset:.1f},{mid_y:.1f} {tcx:.1f},{y2:.1f}"
            lx, ly = (scx + tcx) / 2.0 + curve_offset * 0.7, mid_y

        marker = "url(#accent-arrow)" if e.style != "dashed" else "url(#green-arrow)"
        stroke_col = palette.accent_primary if e.style != "dashed" else palette.accent_secondary
        dash = ' stroke-dasharray="6 4"' if e.style == "dashed" else ""
        parts.append(
            f'  <path d="{path_d}" fill="none" stroke="{stroke_col}" stroke-width="1.9"{dash} marker-end="{marker}"/>'
        )
        if e.label:
            lbl = e.label.replace("_", " ")[:22]
            pill_w = max(58.0, len(lbl) * 6.5 + 14.0)
            parts.append(
                f'  <rect x="{lx - pill_w/2:.1f}" y="{ly - 10:.1f}" width="{pill_w:.1f}" height="18" rx="6" '
                f'fill="{palette.background}" stroke="{palette.paper_line}" stroke-width="1"/>'
                f'<text x="{lx:.1f}" y="{ly + 3:.1f}" text-anchor="middle" font-family="{palette.font_body}" font-size="11.5" fill="{stroke_col}">{rich_svg_text(lbl)}</text>'
            )

    for n in nodes:
        x, y = positions[n.id]
        stroke = palette.accent_primary if n.role == "primary" else palette.primary_ink
        parts.append(
            "  "
            + sketch_rounded_rect(
                x,
                y,
                box_w,
                box_h,
                rx=12.0,
                fill=palette.node_fill,
                stroke=stroke,
                stroke_width=2.2 if n.role == "primary" else 1.8,
                seed=f"cm_{n.id}",
                hand_drawn=palette.hand_drawn,
            )
        )
        parts.append(
            "  "
            + render_centered_text(
                x + box_w / 2.0,
                y + box_h / 2.0 - (6 if n.sublabel else 0),
                wrap_lines(n.label, width=20, max_lines=2),
                font_family=palette.font_body,
                font_size=13,
                fill=palette.primary_ink,
                line_height=15.0,
            )
        )
        if n.sublabel:
            parts.append(
                f'  <text x="{x + box_w / 2.0:.1f}" y="{y + box_h - 8:.1f}" text-anchor="middle" '
                f'font-family="{palette.font_body}" font-size="10.5" fill="{palette.subtext_ink}">{rich_svg_text(n.sublabel[:24])}</text>'
            )

    parts.append("</svg>")
    return "\n".join(parts), width, height
