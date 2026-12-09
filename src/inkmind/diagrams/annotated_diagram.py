"""Mathematical and annotated domain-specific SVG illustration generator."""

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


def _render_loss_landscape(diagram: Diagram, style: str | None) -> tuple[str, int, int]:
    """Render an annotated gradient descent loss curve with step arrows and minima callouts."""
    palette = get_diagram_palette(style)
    width, height = 760, 380
    ox, oy = 84.0, 310.0
    plot_w, plot_h = 560.0, 220.0

    parts = [svg_header(width, height, diagram.title, palette)]

    # Axes
    parts.append(
        f'  <line x1="{ox}" y1="{oy}" x2="{ox + plot_w}" y2="{oy}" stroke="{palette.primary_ink}" stroke-width="2.0" marker-end="url(#ink-arrow)"/>'
        f'  <line x1="{ox}" y1="{oy}" x2="{ox}" y2="{oy - plot_h}" stroke="{palette.primary_ink}" stroke-width="2.0" marker-end="url(#ink-arrow)"/>'
        f'  <text x="{ox + plot_w - 10}" y="{oy + 24}" text-anchor="end" font-family="{palette.font_body}" font-size="13.5" fill="{palette.primary_ink}">Parameter θ</text>'
        f'  <text x="{ox - 16}" y="{oy - plot_h + 12}" text-anchor="end" font-family="{palette.font_body}" font-size="13.5" fill="{palette.primary_ink}">Loss J(θ)</text>'
    )

    # Non-convex loss curve with local minimum (left) and global minimum (right)
    def loss_fn(u: float) -> float:
        # u in [0, 1] -> smooth double-well curve
        return 0.72 * ((u - 0.52) ** 2) + 0.16 * math.sin(u * 3.1 * math.pi) + 0.25

    pts: list[str] = []
    for i in range(101):
        u = i / 100.0
        px = ox + 24.0 + u * (plot_w - 60.0)
        py = oy - 24.0 - loss_fn(u) * (plot_h - 40.0)
        pts.append(f"{px:.1f},{py:.1f}")

    parts.append(
        f'  <polyline points="{" ".join(pts)}" fill="none" stroke="{palette.accent_primary}" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>'
    )

    # Descent step markers along the left slope toward global/local minima
    step_us = [0.06, 0.14, 0.24, 0.36, 0.50]
    step_coords = []
    for u in step_us:
        px = ox + 24.0 + u * (plot_w - 60.0)
        py = oy - 24.0 - loss_fn(u) * (plot_h - 40.0)
        step_coords.append((px, py))

    for idx in range(len(step_coords) - 1):
        x1, y1 = step_coords[idx]
        x2, y2 = step_coords[idx + 1]
        parts.append(
            f'  <path d="M {x1:.1f},{y1:.1f} Q {(x1+x2)/2 + 8:.1f},{(y1+y2)/2 - 14:.1f} {x2 - 2:.1f},{y2 - 3:.1f}" '
            f'fill="none" stroke="{palette.accent_secondary}" stroke-width="2.0" stroke-dasharray="4 3" marker-end="url(#green-arrow)"/>'
        )
    for idx, (px, py) in enumerate(step_coords):
        r = 6.5 if idx == 0 else 5.0
        parts.append(
            f'  <circle cx="{px:.1f}" cy="{py:.1f}" r="{r}" fill="{palette.node_fill}" stroke="{palette.accent_secondary}" stroke-width="2.2"/>'
        )

    # Highlight Global Minimum near u=0.80 and Local Minimum near u=0.50
    min_u = 0.80
    gx = ox + 24.0 + min_u * (plot_w - 60.0)
    gy = oy - 24.0 - loss_fn(min_u) * (plot_h - 40.0)
    parts.append(f'  <circle cx="{gx:.1f}" cy="{gy:.1f}" r="6.5" fill="{palette.accent_highlight}" stroke="{palette.primary_ink}" stroke-width="2.0"/>')

    # Callout annotations (spaced cleanly so labels never overlap)
    sx0, sy0 = step_coords[0]
    lx, ly = step_coords[-1]
    parts.extend([
        f'  <text x="{sx0 - 12:.1f}" y="{sy0 - 20:.1f}" font-family="{palette.font_body}" font-size="12.5" font-weight="700" fill="{palette.primary_ink}">Start θ₀ (high loss)</text>',
        f'  <text x="{step_coords[2][0] + 18:.1f}" y="{step_coords[2][1] - 16:.1f}" font-family="{palette.font_body}" font-size="12" font-weight="700" fill="{palette.accent_secondary}">Step: -η ∇J(θ)</text>',
        f'  <text x="{lx:.1f}" y="{ly + 24:.1f}" text-anchor="middle" font-family="{palette.font_body}" font-size="12" fill="{palette.primary_ink}">Local / saddle basin</text>',
        f'  <text x="{gx:.1f}" y="{gy + 26:.1f}" text-anchor="middle" font-family="{palette.font_body}" font-size="12.5" font-weight="700" fill="{palette.accent_primary}">Global minimum θ*</text>',
    ])

    # Sidebar legend card
    parts.append(
        "  "
        + sketch_rounded_rect(
            620,
            76,
            120,
            132,
            rx=10.0,
            fill=palette.node_fill,
            stroke=palette.paper_line,
            stroke_width=1.6,
            seed="gd_legend",
            hand_drawn=palette.hand_drawn,
        )
        + f'\n  <text x="632" y="100" font-family="{palette.font_heading}" font-size="16" font-weight="700" fill="{palette.primary_ink}">Key Intuition</text>'
        + f'\n  <text x="632" y="124" font-family="{palette.font_body}" font-size="11.5" fill="{palette.subtext_ink}">• Slope &lt; 0 ⇒ move +θ</text>'
        + f'\n  <text x="632" y="144" font-family="{palette.font_body}" font-size="11.5" fill="{palette.subtext_ink}">• Slope &gt; 0 ⇒ move -θ</text>'
        + f'\n  <text x="632" y="164" font-family="{palette.font_body}" font-size="11.5" fill="{palette.subtext_ink}">• Big η risks overshoot</text>'
        + f'\n  <text x="632" y="184" font-family="{palette.font_body}" font-size="11.5" fill="{palette.subtext_ink}">• Small η crawls slowly</text>'
    )

    parts.append("</svg>")
    return "\n".join(parts), width, height


def _render_electrical_transformer(diagram: Diagram, style: str | None) -> tuple[str, int, int]:
    """Render an annotated electromagnetic transformer core schematic."""
    palette = get_diagram_palette(style)
    width, height = 760, 380
    parts = [svg_header(width, height, diagram.title, palette)]

    # Laminated magnetic core (rectangular donut)
    parts.append(
        f'  <rect x="230" y="96" width="300" height="196" rx="14" fill="#E2E8F0" stroke="{palette.primary_ink}" stroke-width="2.4"/>'
        f'  <rect x="285" y="144" width="190" height="100" rx="8" fill="{palette.background}" stroke="{palette.primary_ink}" stroke-width="2.0"/>'
    )

    # Dashed magnetic flux loop Φ inside core
    parts.append(
        f'  <rect x="258" y="120" width="244" height="148" rx="10" fill="none" stroke="{palette.accent_secondary}" stroke-width="2.2" stroke-dasharray="8 6"/>'
        f'  <text x="380" y="114" text-anchor="middle" font-family="{palette.font_body}" font-size="13" font-weight="700" fill="{palette.accent_secondary}">Alternating Magnetic Flux Φ(t)</text>'
    )

    # Primary coil turns on left limb
    for i in range(5):
        cy = 136 + i * 24
        parts.append(
            f'  <path d="M 192,{cy} C 218,{cy - 8} 292,{cy - 8} 292,{cy + 10}" fill="none" stroke="{palette.accent_primary}" stroke-width="3.2" stroke-linecap="round"/>'
        )
    parts.append(
        f'  <line x1="140" y1="136" x2="192" y2="136" stroke="{palette.accent_primary}" stroke-width="2.6"/>'
        f'  <line x1="140" y1="242" x2="292" y2="242" stroke="{palette.accent_primary}" stroke-width="2.6"/>'
        f'  <circle cx="136" cy="189" r="22" fill="{palette.node_fill}" stroke="{palette.accent_primary}" stroke-width="2.2"/>'
        f'  <text x="136" y="194" text-anchor="middle" font-family="{palette.font_body}" font-size="15" font-weight="700" fill="{palette.accent_primary}">~ AC</text>'
        f'  <line x1="136" y1="136" x2="136" y2="167" stroke="{palette.accent_primary}" stroke-width="2.2"/>'
        f'  <line x1="136" y1="211" x2="136" y2="242" stroke="{palette.accent_primary}" stroke-width="2.2"/>'
    )

    # Secondary coil turns on right limb (fewer or more turns — step-down/step-up visual)
    for i in range(3):
        cy = 154 + i * 32
        parts.append(
            f'  <path d="M 468,{cy} C 468,{cy - 10} 544,{cy - 10} 568,{cy}" fill="none" stroke="{palette.primary_ink}" stroke-width="3.2" stroke-linecap="round"/>'
        )
    parts.append(
        f'  <line x1="568" y1="154" x2="628" y2="154" stroke="{palette.primary_ink}" stroke-width="2.6"/>'
        f'  <line x1="468" y1="226" x2="628" y2="226" stroke="{palette.primary_ink}" stroke-width="2.6"/>'
        f'  <rect x="614" y="166" width="28" height="48" rx="4" fill="{palette.node_fill}" stroke="{palette.primary_ink}" stroke-width="2.2"/>'
        f'  <text x="628" y="194" text-anchor="middle" font-family="{palette.font_body}" font-size="11" font-weight="700" fill="{palette.primary_ink}">Load</text>'
        f'  <line x1="628" y1="154" x2="628" y2="166" stroke="{palette.primary_ink}" stroke-width="2.2"/>'
        f'  <line x1="628" y1="214" x2="628" y2="226" stroke="{palette.primary_ink}" stroke-width="2.2"/>'
    )

    # Labels & Turns Ratio callout
    parts.extend([
        f'  <text x="136" y="114" text-anchor="middle" font-family="{palette.font_heading}" font-size="16" font-weight="700" fill="{palette.accent_primary}">Primary (Nₚ turns)</text>',
        f'  <text x="136" y="274" text-anchor="middle" font-family="{palette.font_mono}" font-size="12" fill="{palette.primary_ink}">Vₚ , Iₚ</text>',
        f'  <text x="618" y="122" text-anchor="middle" font-family="{palette.font_heading}" font-size="16" font-weight="700" fill="{palette.primary_ink}">Secondary (Nₛ turns)</text>',
        f'  <text x="628" y="256" text-anchor="middle" font-family="{palette.font_mono}" font-size="12" fill="{palette.primary_ink}">Vₛ , Iₛ</text>',
        f'  <rect x="260" y="314" width="240" height="44" rx="10" fill="{palette.node_fill}" stroke="{palette.accent_primary}" stroke-width="1.8"/>',
        f'  <text x="380" y="341" text-anchor="middle" font-family="{palette.font_mono}" font-size="14" font-weight="700" fill="{palette.primary_ink}">Vₚ / Vₛ = Nₚ / Nₛ = Iₛ / Iₚ</text>',
    ])

    parts.append("</svg>")
    return "\n".join(parts), width, height


def _render_equity_dilution(diagram: Diagram, style: str | None) -> tuple[str, int, int]:
    """Render Pre-Money -> Investment -> Post-Money ownership & dilution visual."""
    palette = get_diagram_palette(style)
    width, height = 760, 340
    parts = [svg_header(width, height, diagram.title, palette)]

    # Before investment bar
    parts.extend([
        f'  <text x="180" y="88" text-anchor="middle" font-family="{palette.font_heading}" font-size="18" font-weight="700" fill="{palette.primary_ink}">Before Seed Round (Pre-Money)</text>',
        f'  <rect x="70" y="106" width="220" height="72" rx="10" fill="{palette.accent_primary}" opacity="0.18" stroke="{palette.accent_primary}" stroke-width="2.2"/>',
        f'  <text x="180" y="138" text-anchor="middle" font-family="{palette.font_body}" font-size="15" font-weight="700" fill="{palette.primary_ink}">Founders: 100%</text>',
        f'  <text x="180" y="159" text-anchor="middle" font-family="{palette.font_mono}" font-size="10.5" fill="{palette.subtext_ink}">1.0M shares • $4M Pre-Money</text>',
    ])

    # Arrow + Investment Injection
    parts.extend([
        f'  <path d="M 304,142 L 386,142" stroke="{palette.accent_secondary}" stroke-width="2.8" marker-end="url(#green-arrow)"/>',
        f'  <rect x="304" y="96" width="84" height="36" rx="8" fill="{palette.accent_highlight}" stroke="{palette.primary_ink}" stroke-width="1.5"/>',
        f'  <text x="346" y="119" text-anchor="middle" font-family="{palette.font_mono}" font-size="11.5" font-weight="700" fill="{palette.primary_ink}">+$1M Cash</text>',
    ])

    # After investment bar (wider pie = $5M post-money)
    parts.extend([
        f'  <text x="555" y="88" text-anchor="middle" font-family="{palette.font_heading}" font-size="18" font-weight="700" fill="{palette.primary_ink}">After Round ($5M Post-Money)</text>',
        f'  <rect x="402" y="106" width="220" height="72" rx="8" fill="{palette.accent_primary}" opacity="0.18" stroke="{palette.accent_primary}" stroke-width="2.2"/>',
        f'  <text x="512" y="138" text-anchor="middle" font-family="{palette.font_body}" font-size="14.5" font-weight="700" fill="{palette.primary_ink}">Founders: 80%</text>',
        f'  <text x="512" y="159" text-anchor="middle" font-family="{palette.font_mono}" font-size="10.5" fill="{palette.subtext_ink}">1.0M shares • Value still $4M</text>',
        f'  <rect x="626" y="106" width="90" height="72" rx="8" fill="{palette.accent_secondary}" opacity="0.22" stroke="{palette.accent_secondary}" stroke-width="2.2"/>',
        f'  <text x="671" y="138" text-anchor="middle" font-family="{palette.font_body}" font-size="14" font-weight="700" fill="{palette.primary_ink}">Investor</text>',
        f'  <text x="671" y="159" text-anchor="middle" font-family="{palette.font_mono}" font-size="10.5" fill="{palette.subtext_ink}">20% ($1M)</text>',
    ])

    # Takeaway callout bar
    parts.extend([
        "  "
        + sketch_rounded_rect(
            70,
            216,
            638,
            84,
            rx=10.0,
            fill=palette.node_fill,
            stroke=palette.paper_line,
            stroke_width=1.8,
            seed="eq_note",
            hand_drawn=palette.hand_drawn,
        ),
        f'  <text x="92" y="246" font-family="{palette.font_heading}" font-size="17" font-weight="700" fill="{palette.accent_primary}">Key Insight: Dilution shrinks percentage, not necessarily dollar value</text>',
        f'  <text x="92" y="272" font-family="{palette.font_body}" font-size="13" fill="{palette.primary_ink}">Post-Money = Pre-Money + Investment  ⇒  Investor Share = Investment / Post-Money = $1M / $5M = 20%</text>',
    ])

    parts.append("</svg>")
    return "\n".join(parts), width, height


def render_annotated_or_math_svg(diagram: Diagram, style: str | None = None) -> tuple[str, int, int]:
    """Render either a domain-specific annotated schematic or general annotated/math diagram."""
    hint = str(diagram.parameters.get("preset", "")).lower()
    haystack = f"{diagram.title} {diagram.concept} {hint}".lower()

    if "loss" in haystack or "gradient" in haystack or hint == "convex_descent":
        return _render_loss_landscape(diagram, style)
    if "transformer" in haystack or "winding" in haystack or "magnetic" in haystack or hint == "electrical_transformer":
        return _render_electrical_transformer(diagram, style)
    if "dilution" in haystack or "valuation" in haystack or "equity" in haystack or hint == "equity_dilution":
        return _render_equity_dilution(diagram, style)

    # Generic annotated diagram using nodes + callouts
    palette = get_diagram_palette(style)
    nodes = diagram.nodes
    width = 760
    cols = min(3, max(1, len(nodes)))
    rows = max(1, (len(nodes) + cols - 1) // cols)
    box_w, box_h = 200.0, 74.0
    gap_x, gap_y = 36.0, 52.0
    height = int(96 + rows * box_h + max(0, rows - 1) * gap_y + (72 if diagram.callouts else 28))

    parts = [svg_header(width, height, diagram.title, palette)]
    start_x = (width - (cols * box_w + (cols - 1) * gap_x)) / 2.0
    for idx, node in enumerate(nodes):
        r, c = idx // cols, idx % cols
        bx = start_x + c * (box_w + gap_x)
        by = 76.0 + r * (box_h + gap_y)
        col = palette.accent_primary if idx == 0 else palette.primary_ink
        parts.append(
            "  "
            + sketch_rounded_rect(
                bx,
                by,
                box_w,
                box_h,
                rx=10.0,
                fill=palette.node_fill,
                stroke=col,
                stroke_width=2.0,
                seed=f"ann_{node.id}",
                hand_drawn=palette.hand_drawn,
            )
        )
        parts.append(
            "  "
            + render_centered_text(
                bx + box_w / 2.0,
                by + box_h / 2.0 - (7 if node.sublabel else 0),
                wrap_lines(node.label, width=22, max_lines=2),
                font_family=palette.font_body,
                font_size=13,
                fill=palette.primary_ink,
            )
        )
        if node.sublabel:
            parts.append(
                f'  <text x="{bx + box_w / 2.0:.1f}" y="{by + box_h - 10:.1f}" text-anchor="middle" '
                f'font-family="{palette.font_body}" font-size="11" fill="{palette.subtext_ink}">{rich_svg_text(node.sublabel[:26])}</text>'
            )

    if diagram.callouts:
        cy = height - 66.0
        parts.append(
            "  "
            + sketch_rounded_rect(
                36,
                cy,
                width - 72,
                46,
                rx=8.0,
                fill=palette.node_fill,
                stroke=palette.accent_secondary,
                stroke_width=1.6,
                seed="ann_callout",
                hand_drawn=palette.hand_drawn,
            )
            + f'\n  <text x="54" y="{cy + 28:.1f}" font-family="{palette.font_body}" font-size="13" fill="{palette.primary_ink}">Note: {rich_svg_text(diagram.callouts[0].text[:86])}</text>'
        )

    parts.append("</svg>")
    return "\n".join(parts), width, height
