"""Layered native vector SVG page renderer supporting embedded raster illustrations and editable annotations."""

from __future__ import annotations

import base64
import re
import textwrap
import xml.etree.ElementTree as ET
from pathlib import Path

from inkmind.diagrams.svg_utils import esc, rich_svg_text, sketch_rounded_rect
from inkmind.exceptions import RenderError
from inkmind.handwriting.glyph_svg import render_text_as_handwriting_svg_paths
from inkmind.handwriting.profiles import resolve_handwriting_style
from inkmind.rendering.math_renderer import format_rich_text_svg, latex_to_unicode
from inkmind.rendering.pagination import MM_TO_PX, PageBlock, RenderedPage, paginate_notebook
from inkmind.rendering.themes import ThemeSpec, resolve_theme
from inkmind.schemas.notebook import Notebook
from inkmind.schemas.visual import ContentDensity, HandwritingStyle


def _wrap(text: str, width: int = 86) -> list[str]:
    out: list[str] = []
    for para in str(text).splitlines() or [""]:
        wrapped = textwrap.wrap(para.strip(), width=width)
        out.extend(wrapped if wrapped else [""])
    return out


def _strip_xml_decl(svg_text: str) -> str:
    return re.sub(r"^\s*<\?xml[^>]*\?>\s*", "", svg_text.strip())


def _raster_data_uri(file_path: str | None) -> str | None:
    if not file_path:
        return None
    p = Path(file_path)
    if not p.exists() or not p.is_file():
        return None
    ext = p.suffix.lstrip(".").lower() or "png"
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:image/{ext};base64,{b64}"


def _draw_visual_plate_svg(
    visual: dict,
    *,
    x: float,
    y: float,
    w: float,
    max_h: float,
    theme: ThemeSpec,
    font_h: str,
    font_b: str,
    font_m: str,
    seed: str,
    image_layer: list[str],
    annotation_layer: list[str],
) -> float:
    """Draw a raster visual plate (or honest pending frame) plus editable annotation labels."""
    box_h = min(max_h, 235.0)
    annotation_layer.append(
        "    "
        + sketch_rounded_rect(
            x,
            y,
            w,
            box_h,
            rx=9,
            fill="#FFFFFF",
            stroke=theme.primary_ink,
            stroke_width=1.7,
            seed=seed,
            hand_drawn=True,
        )
    )
    annotation_layer.append(
        f'    <text x="{x + 10:.1f}" y="{y + 20:.1f}" font-family="{font_h}" font-size="15" font-weight="700" fill="{theme.primary_ink}">{rich_svg_text(str(visual.get("subject", ""))[:44])}</text>'
    )

    data_uri = _raster_data_uri(visual.get("file_path")) or visual.get("img_src")
    img_y = y + 28.0
    img_h = max(72.0, box_h - 72.0)
    if data_uri and str(data_uri).startswith("data:image"):
        image_layer.append(
            f'    <image href="{data_uri}" x="{x + 10:.1f}" y="{img_y:.1f}" width="{w - 20:.1f}" height="{img_h:.1f}" preserveAspectRatio="xMidYMid meet"/>'
        )
    else:
        annotation_layer.append(
            f'    <rect x="{x + 10:.1f}" y="{img_y:.1f}" width="{w - 20:.1f}" height="{img_h:.1f}" rx="6" fill="#FEF3C7" fill-opacity="0.35" stroke="{theme.accent_primary}" stroke-dasharray="5 4" stroke-width="1.3"/>'
        )
        annotation_layer.append(
            f'    <text x="{x + 18:.1f}" y="{img_y + 22:.1f}" font-family="{font_m}" font-size="10" font-weight="700" fill="#B45309">PENDING AI ILLUSTRATION</text>'
        )
        err = str(visual.get("error_reason") or "No image provider configured")
        for idx_l, ln in enumerate(_wrap(err, max(24, int((w - 36) / 6.2)))[:3]):
            annotation_layer.append(
                f'    <text x="{x + 18:.1f}" y="{img_y + 40 + idx_l * 14:.1f}" font-family="{font_b}" font-size="10.5" fill="{theme.muted_ink}">{rich_svg_text(ln)}</text>'
            )

    labels = visual.get("labels") or []
    if labels:
        lbl_str = " • ".join(str(lbl) for lbl in labels[:4])
        annotation_layer.append(
            f'    <text x="{x + 10:.1f}" y="{y + box_h - 24:.1f}" font-family="{font_b}" font-size="11" font-weight="700" fill="{theme.accent_primary}">Labels: {rich_svg_text(lbl_str[:62])}</text>'
        )
    anns = visual.get("annotations") or []
    if anns:
        annotation_layer.append(
            f'    <text x="{x + 10:.1f}" y="{y + box_h - 8:.1f}" font-family="{font_h}" font-size="12.5" fill="{theme.accent_secondary}">✎ {rich_svg_text(str(anns[0])[:62])}</text>'
        )

    return box_h


def _draw_single_block_svg(
    blk: PageBlock,
    *,
    x: float,
    y: float,
    w: float,
    max_y: float,
    theme: ThemeSpec,
    hw: HandwritingStyle,
    font_h: str,
    font_b: str,
    font_m: str,
    seed: str,
    text_layer: list[str],
    image_layer: list[str],
    diagram_layer: list[str],
    annotation_layer: list[str],
) -> float:
    """Draw an atomic `PageBlock` into layered SVG groups and return consumed vertical height."""
    avail_h = max(30.0, max_y - y)
    wrap_chars = max(26, int(w / 7.2))

    if blk.kind == "concept_core":
        c = blk.payload["concept"]
        split_role = blk.payload.get("split_role")
        expl_text = str(blk.payload.get("explanation_text_override") or c.explanation_text())
        def_lines = [] if split_role == "cont" else _wrap(f"Definition: {c.definition}", wrap_chars)[:3]
        expl_lines = _wrap(expl_text, wrap_chars)[:8]
        title_str = f"{c.name} (cont.)" if split_role == "cont" else c.name
        box_h = min(avail_h, 34.0 + (len(def_lines) + len(expl_lines)) * 16.5 + 12.0)
        annotation_layer.append(
            f'    <line x1="{x:.1f}" y1="{y + 4:.1f}" x2="{x:.1f}" y2="{y + box_h - 4:.1f}" stroke="{theme.accent_primary}" stroke-width="2.4" stroke-dasharray="5 3"/>'
        )
        text_layer.append(
            f'    <text x="{x + 10:.1f}" y="{y + 20:.1f}" font-family="{font_h}" font-size="18" font-weight="700" fill="{theme.accent_primary}">{rich_svg_text(title_str)}</text>'
        )
        ty = y + 38.0
        for ln in def_lines:
            if ty < y + box_h - 4:
                text_layer.append(
                    f'    <text x="{x + 10:.1f}" y="{ty:.1f}" font-family="{font_b}" font-size="12" font-weight="700" fill="{theme.primary_ink}">{rich_svg_text(ln)}</text>'
                )
                ty += 16.0
        for ln in expl_lines:
            if ty < y + box_h - 4:
                text_layer.append(
                    f'    <text x="{x + 10:.1f}" y="{ty:.1f}" font-family="{font_b}" font-size="12" fill="{theme.primary_ink}">{rich_svg_text(ln)}</text>'
                )
                ty += 16.0
        return box_h + 8.0

    if blk.kind == "formula":
        f = blk.payload["formula"]
        rendered_math = f.plain_text or latex_to_unicode(f.latex)
        var_items = [f"{k}: {v}" for k, v in list(f.variables.items())[:3]]
        box_h = min(avail_h, 56.0 + (18.0 if var_items else 0.0))
        annotation_layer.append(
            "    "
            + sketch_rounded_rect(
                x, y, w, box_h, rx=8, fill="#FFFFFF", stroke=theme.primary_ink, stroke_width=1.6, seed=seed, hand_drawn=False
            )
        )
        text_layer.append(
            f'    <text x="{x + 10:.1f}" y="{y + 17:.1f}" font-family="{font_m}" font-size="10" fill="{theme.accent_primary}">{rich_svg_text((f.name or "FORMULA").upper()[:36])}</text>'
        )
        text_layer.append(
            f'    <text x="{x + w / 2:.1f}" y="{y + 40:.1f}" text-anchor="middle" font-family="{font_m}" font-size="13" font-weight="700" fill="{theme.primary_ink}">{format_rich_text_svg(rendered_math[:max(24, wrap_chars - 4)])}</text>'
        )
        if var_items and box_h >= 68:
            text_layer.append(
                f'    <text x="{x + 10:.1f}" y="{y + 62:.1f}" font-family="{font_b}" font-size="10.5" fill="{theme.muted_ink}">{rich_svg_text(" | ".join(var_items)[:wrap_chars])}</text>'
            )
        return box_h + 8.0

    if blk.kind == "analogy":
        a = blk.payload["analogy"]
        alines = _wrap(f"Analogy: {a.scenario} — {a.mapping}", wrap_chars)[:4]
        box_h = min(avail_h, 24.0 + len(alines) * 16.0 + (16.0 if a.limitations else 4.0))
        annotation_layer.append(
            "    "
            + sketch_rounded_rect(
                x, y, w, box_h, rx=9, fill="#FFFBEB", stroke=theme.muted_ink, stroke_width=1.3, seed=seed, hand_drawn=True
            )
        )
        ty = y + 19.0
        for ln in alines:
            if ty < y + box_h - 4:
                text_layer.append(
                    f'    <text x="{x + 10:.1f}" y="{ty:.1f}" font-family="{font_b}" font-size="11.5" fill="{theme.primary_ink}">{rich_svg_text(ln)}</text>'
                )
                ty += 15.5
        if a.limitations and ty < y + box_h - 3:
            text_layer.append(
                f'    <text x="{x + 10:.1f}" y="{ty:.1f}" font-family="{font_b}" font-size="10.5" fill="{theme.muted_ink}">Limit: {rich_svg_text(a.limitations[:wrap_chars - 7])}</text>'
            )
        return box_h + 8.0

    if blk.kind == "example":
        ex = blk.payload["example"]
        ex_lines = _wrap(ex.description, wrap_chars)[:3]
        step_lines = [f"{i + 1}. {s}" for i, s in enumerate(ex.steps[:3])]
        box_h = min(avail_h, 34.0 + (len(ex_lines) + len(step_lines)) * 16.0 + (18.0 if ex.result else 4.0))
        annotation_layer.append(
            "    "
            + sketch_rounded_rect(
                x, y, w, box_h, rx=8, fill="#FFFFFF", stroke=theme.accent_secondary, stroke_width=1.6, seed=seed, hand_drawn=True
            )
        )
        text_layer.append(
            f'    <text x="{x + 10:.1f}" y="{y + 20:.1f}" font-family="{font_h}" font-size="15.5" font-weight="700" fill="{theme.accent_secondary}">Example: {rich_svg_text((ex.title or ex.kind.value)[:38])}</text>'
        )
        ty = y + 36.0
        for ln in ex_lines + step_lines:
            if ty < y + box_h - 6:
                text_layer.append(
                    f'    <text x="{x + 10:.1f}" y="{ty:.1f}" font-family="{font_b}" font-size="11.5" fill="{theme.primary_ink}">{rich_svg_text(ln[:wrap_chars])}</text>'
                )
                ty += 15.5
        if ex.result and ty < y + box_h - 4:
            text_layer.append(
                f'    <text x="{x + 10:.1f}" y="{ty:.1f}" font-family="{font_b}" font-size="11.5" font-weight="700" fill="{theme.accent_secondary}">⇒ {rich_svg_text(ex.result[:wrap_chars - 3])}</text>'
            )
        return box_h + 8.0

    if blk.kind == "relationships":
        c = blk.payload["concept"]
        lines = [f"• {rel.target}: {rel.explanation}" for rel in c.relationships[:3]]
        if c.key_takeaway:
            lines.append(f"★ {c.key_takeaway}")
        box_h = min(avail_h, 24.0 + max(1, len(lines)) * 16.0)
        annotation_layer.append(
            f'    <line x1="{x:.1f}" y1="{y + 3:.1f}" x2="{x:.1f}" y2="{y + box_h - 3:.1f}" stroke="{theme.paper_line}" stroke-width="2.2"/>'
        )
        ty = y + 18.0
        for ln in lines:
            if ty < y + box_h - 3:
                text_layer.append(
                    f'    <text x="{x + 9:.1f}" y="{ty:.1f}" font-family="{font_b}" font-size="11" fill="{theme.primary_ink}">{rich_svg_text(ln[:wrap_chars])}</text>'
                )
                ty += 15.5
        return box_h + 6.0

    return 0.0


def _render_single_svg_page(
    notebook: Notebook,
    page: RenderedPage,
    theme: ThemeSpec,
    hw: HandwritingStyle,
) -> str:
    """Render one `RenderedPage` as a layered, XML-valid vector SVG document."""
    layout = notebook.page_layout
    density = notebook.content_density or layout.content_density or ContentDensity.COMPACT
    w = int(round(layout.width_mm * MM_TO_PX))
    h = int(round(layout.height_mm * MM_TO_PX))
    pad_l = int(round(layout.margin_left_mm * MM_TO_PX))
    pad_r = int(round(layout.margin_right_mm * MM_TO_PX))
    pad_t = int(round(layout.margin_top_mm * MM_TO_PX))
    pad_b = int(round(layout.margin_bottom_mm * MM_TO_PX))
    content_w = max(320, w - pad_l - pad_r)

    font_h = f"'{theme.heading_font}', 'Caveat', cursive, sans-serif"
    font_b = f"'{theme.body_font}', 'Patrick Hand', 'Inter', sans-serif"
    font_m = f"'{theme.mono_font}', 'JetBrains Mono', monospace"

    bg_layer: list[str] = [f'    <rect x="0" y="0" width="{w}" height="{h}" fill="{theme.background}"/>']
    if theme.paper_pattern in {"lined", "sketch_paper"}:
        for py in range(pad_t + 30, h - pad_b, 24):
            bg_layer.append(f'    <line x1="0" y1="{py}" x2="{w}" y2="{py}" stroke="{theme.paper_line}" stroke-width="0.85"/>')
        margin_x = max(22, pad_l - 12)
        bg_layer.append(f'    <line x1="{margin_x}" y1="0" x2="{margin_x}" y2="{h}" stroke="{theme.margin_line}" stroke-width="1.15"/>')
    elif theme.paper_pattern == "grid":
        for px in range(0, w, 20):
            bg_layer.append(f'    <line x1="{px}" y1="0" x2="{px}" y2="{h}" stroke="{theme.paper_line}" stroke-width="0.6"/>')
        for py in range(0, h, 20):
            bg_layer.append(f'    <line x1="0" y1="{py}" x2="{w}" y2="{py}" stroke="{theme.paper_line}" stroke-width="0.6"/>')
    elif theme.paper_pattern == "dot":
        for px in range(12, w, 22):
            for py in range(12, h, 22):
                bg_layer.append(f'    <circle cx="{px}" cy="{py}" r="1.1" fill="{theme.paper_line}"/>')

    text_layer: list[str] = []
    image_layer: list[str] = []
    diagram_layer: list[str] = []
    annotation_layer: list[str] = []

    # Header & Footer
    text_layer.append(
        f'    <text x="{pad_l}" y="{pad_t}" font-family="{font_b}" font-size="10.5" fill="{theme.muted_ink}">InkMind • {rich_svg_text(notebook.title)}</text>'
    )
    text_layer.append(
        f'    <text x="{w - pad_r}" y="{pad_t}" text-anchor="end" font-family="{font_b}" font-size="10.5" fill="{theme.muted_ink}">{rich_svg_text(page.section_heading or page.chapter_title or notebook.subject)}</text>'
    )
    annotation_layer.append(
        f'    <line x1="{pad_l}" y1="{pad_t + 7}" x2="{w - pad_r}" y2="{pad_t + 7}" stroke="{theme.paper_line}" stroke-width="1" stroke-dasharray="4 3"/>'
    )

    footer_y = h - pad_b + 6
    annotation_layer.append(
        f'    <line x1="{pad_l}" y1="{footer_y - 14}" x2="{w - pad_r}" y2="{footer_y - 14}" stroke="{theme.paper_line}" stroke-width="1" stroke-dasharray="4 3"/>'
    )
    text_layer.append(
        f'    <text x="{pad_l}" y="{footer_y}" font-family="{font_b}" font-size="10.5" fill="{theme.muted_ink}">{esc(theme.display_name)} • {esc(density.value.title())}</text>'
    )
    if layout.show_page_numbers:
        text_layer.append(
            f'    <text x="{w - pad_r}" y="{footer_y}" text-anchor="end" font-family="{font_b}" font-size="10.5" fill="{theme.muted_ink}">Page {page.page_number} of {page.total_pages}</text>'
        )

    y = float(pad_t + 20)
    max_y = float(footer_y - 20)
    wrap_chars = max(48, int(content_w / 7.2))

    for blk_idx, blk in enumerate(page.blocks):
        if y >= max_y - 18:
            break

        if blk.kind == "cover":
            nb = blk.payload["notebook"]
            title_svg, tw, th = render_text_as_handwriting_svg_paths(
                nb.title,
                hw,
                role="heading",
                font_size_px=26.0,
                max_width_px=content_w - 20.0,
                seed=f"cov_t_{page.page_number}",
            )
            nested_title = re.sub(
                r"<svg\b([^>]*)>",
                f'<svg x="{pad_l}" y="{y + 14:.1f}" width="{tw:.1f}" height="{th:.1f}" viewBox="0 0 {tw:.1f} {th:.1f}">',
                _strip_xml_decl(title_svg),
                count=1,
            )
            text_layer.append(
                f'    <text x="{pad_l}" y="{y + 12}" font-family="{font_m}" font-size="10" fill="{theme.accent_primary}">{esc(nb.subject.upper())} • {esc(nb.learner_level.value.upper())} • {esc(density.value.upper())}</text>'
            )
            text_layer.append(f"    {nested_title}")
            oy = y + th + 20
            for obj in (nb.learning_objectives[:3] if density != ContentDensity.REVISION else []):
                if oy < max_y - 10:
                    text_layer.append(
                        f'    <text x="{pad_l + 8}" y="{oy:.1f}" font-family="{font_b}" font-size="11.5" fill="{theme.muted_ink}">• {rich_svg_text(obj[:wrap_chars - 2])}</text>'
                    )
                    oy += 16
            annotation_layer.append(
                f'    <line x1="{pad_l}" y1="{oy + 2:.1f}" x2="{w - pad_r}" y2="{oy + 2:.1f}" stroke="{theme.primary_ink}" stroke-width="1.8"/>'
            )
            y = oy + 12

        elif blk.kind == "chapter_header":
            ch = blk.payload["chapter"]
            annotation_layer.append(f'    <rect x="{pad_l}" y="{y}" width="3.5" height="28" fill="{theme.accent_primary}"/>')
            text_layer.append(
                f'    <text x="{pad_l + 12}" y="{y + 21}" font-family="{font_h}" font-size="21" font-weight="700" fill="{theme.primary_ink}">Chapter {blk.payload["chapter_number"]}: {rich_svg_text(ch.title[:54])}</text>'
            )
            y += 36

        elif blk.kind == "section_header":
            sec = blk.payload["section"]
            text_layer.append(
                f'    <text x="{pad_l}" y="{y + 20}" font-family="{font_h}" font-size="19" font-weight="700" fill="{theme.accent_primary}">{rich_svg_text(sec.heading[:62])}</text>'
            )
            annotation_layer.append(
                f'    <path d="M {pad_l},{y + 25:.1f} Q {pad_l + min(220, len(sec.heading) * 5):.1f},{y + 27:.1f} {pad_l + min(content_w, len(sec.heading) * 10 + 18):.1f},{y + 24:.1f}" fill="none" stroke="{theme.accent_primary}" stroke-width="1.8"/>'
            )
            y += 33

        elif blk.kind == "spread_pair":
            left_w = content_w * 0.54
            right_w = content_w - left_w - 14.0
            left_blk = PageBlock(kind="concept_core", estimated_height_px=200.0, payload=blk.payload["left"])
            lh = _draw_single_block_svg(
                left_blk,
                x=float(pad_l),
                y=y,
                w=left_w,
                max_y=max_y,
                theme=theme,
                hw=hw,
                font_h=font_h,
                font_b=font_b,
                font_m=font_m,
                seed=f"sp_l_{blk_idx}",
                text_layer=text_layer,
                image_layer=image_layer,
                diagram_layer=diagram_layer,
                annotation_layer=annotation_layer,
            )
            rh = _draw_visual_plate_svg(
                blk.payload["right_visual"],
                x=pad_l + left_w + 14.0,
                y=y,
                w=right_w,
                max_h=max_y - y,
                theme=theme,
                font_h=font_h,
                font_b=font_b,
                font_m=font_m,
                seed=f"sp_r_{blk_idx}",
                image_layer=image_layer,
                annotation_layer=annotation_layer,
            )
            y += max(lh, rh + 8.0)

        elif blk.kind == "compact_grid_pair":
            half_w = (content_w - 12.0) / 2.0
            lh = _draw_single_block_svg(
                blk.payload["left_block"],
                x=float(pad_l),
                y=y,
                w=half_w,
                max_y=max_y,
                theme=theme,
                hw=hw,
                font_h=font_h,
                font_b=font_b,
                font_m=font_m,
                seed=f"cg_l_{blk_idx}",
                text_layer=text_layer,
                image_layer=image_layer,
                diagram_layer=diagram_layer,
                annotation_layer=annotation_layer,
            )
            rh = _draw_single_block_svg(
                blk.payload["right_block"],
                x=pad_l + half_w + 12.0,
                y=y,
                w=half_w,
                max_y=max_y,
                theme=theme,
                hw=hw,
                font_h=font_h,
                font_b=font_b,
                font_m=font_m,
                seed=f"cg_r_{blk_idx}",
                text_layer=text_layer,
                image_layer=image_layer,
                diagram_layer=diagram_layer,
                annotation_layer=annotation_layer,
            )
            y += max(lh, rh)

        elif blk.kind == "visual_plate":
            vh = _draw_visual_plate_svg(
                blk.payload["visual"],
                x=float(pad_l),
                y=y,
                w=float(content_w),
                max_h=max_y - y,
                theme=theme,
                font_h=font_h,
                font_b=font_b,
                font_m=font_m,
                seed=f"vp_{blk_idx}",
                image_layer=image_layer,
                annotation_layer=annotation_layer,
            )
            y += vh + 8.0

        elif blk.kind in {"concept_core", "formula", "analogy", "example"}:
            bh = _draw_single_block_svg(
                blk,
                x=float(pad_l),
                y=y,
                w=float(content_w),
                max_y=max_y,
                theme=theme,
                hw=hw,
                font_h=font_h,
                font_b=font_b,
                font_m=font_m,
                seed=f"sb_{blk_idx}",
                text_layer=text_layer,
                image_layer=image_layer,
                diagram_layer=diagram_layer,
                annotation_layer=annotation_layer,
            )
            y += bh

        elif blk.kind == "relationships":
            c = blk.payload["concept"]
            rel_lines = [f"→ {r.target} ({r.relationship.replace('_', ' ')}): {r.explanation}" for r in c.relationships[:3]]
            if c.key_takeaway:
                rel_lines.append(f"★ {c.key_takeaway}")
            box_h = min(max_y - y, 18.0 + len(rel_lines) * 16.5)
            annotation_layer.append(f'    <line x1="{pad_l}" y1="{y}" x2="{pad_l}" y2="{y + box_h}" stroke="{theme.paper_line}" stroke-width="2.2"/>')
            ty = y + 16
            for ln in rel_lines:
                if ty < y + box_h:
                    text_layer.append(
                        f'    <text x="{pad_l + 10}" y="{ty:.1f}" font-family="{font_b}" font-size="11.5" fill="{theme.primary_ink}">{rich_svg_text(ln[:wrap_chars])}</text>'
                    )
                    ty += 16
            y += box_h + 8

        elif blk.kind == "diagram":
            diag = blk.payload["diagram"]
            if diag.svg_content:
                meta_w = diag.metadata.width if diag.metadata else 760
                meta_h = diag.metadata.height if diag.metadata else 360
                avail_h = max(110.0, min(280.0, max_y - y - 20.0))
                scale = min(content_w / max(1, meta_w), avail_h / max(1, meta_h))
                draw_w = meta_w * scale
                draw_h = meta_h * scale
                dx = pad_l + (content_w - draw_w) / 2.0
                nested = re.sub(
                    r"<svg\b([^>]*)>",
                    f'<svg x="{dx:.1f}" y="{y:.1f}" width="{draw_w:.1f}" height="{draw_h:.1f}" viewBox="0 0 {meta_w} {meta_h}">',
                    _strip_xml_decl(diag.svg_content),
                    count=1,
                )
                diagram_layer.append(f"    {nested}")
                y += draw_h + 12
                if diag.caption and y < max_y - 10:
                    text_layer.append(
                        f'    <text x="{pad_l + content_w / 2:.1f}" y="{y:.1f}" text-anchor="middle" font-family="{font_b}" font-size="11" fill="{theme.muted_ink}">{rich_svg_text(diag.caption[:wrap_chars])}</text>'
                    )
                    y += 14

        elif blk.kind == "comparison_table":
            tbl = blk.payload["table"]
            row_count = min(5, len(tbl.rows))
            box_h = min(max_y - y, 42.0 + (row_count + 1) * 20.0)
            annotation_layer.append(
                "    "
                + sketch_rounded_rect(
                    pad_l, y, content_w, box_h, rx=7, fill="#FFFFFF", stroke=theme.paper_line, stroke_width=1.3, seed=f"tb_{blk_idx}", hand_drawn=False
                )
            )
            text_layer.append(
                f'    <text x="{pad_l + 10}" y="{y + 18}" font-family="{font_h}" font-size="15.5" font-weight="700" fill="{theme.accent_primary}">{rich_svg_text(tbl.title)}</text>'
            )
            col_w = (content_w - 20) / max(1, len(tbl.headers))
            ty = y + 36
            for c_idx, hdr in enumerate(tbl.headers):
                text_layer.append(
                    f'    <text x="{pad_l + 10 + c_idx * col_w:.1f}" y="{ty}" font-family="{font_b}" font-size="11.5" font-weight="700" fill="{theme.primary_ink}">{rich_svg_text(hdr[:22])}</text>'
                )
            ty += 18
            for row in tbl.rows[:row_count]:
                for c_idx, cell in enumerate(row[: len(tbl.headers)]):
                    text_layer.append(
                        f'    <text x="{pad_l + 10 + c_idx * col_w:.1f}" y="{ty}" font-family="{font_b}" font-size="11" fill="{theme.muted_ink}">{rich_svg_text(cell[:24])}</text>'
                    )
                ty += 18
            y += box_h + 8

        elif blk.kind == "sticky_note":
            notes = blk.payload["notes"]
            box_h = min(max_y - y, 26.0 + len(notes) * 16.0)
            annotation_layer.append(
                "    "
                + sketch_rounded_rect(
                    pad_l, y, content_w, box_h, rx=7, fill=theme.accent_highlight, stroke=theme.muted_ink, stroke_width=1.1, seed=f"sn_{blk_idx}", hand_drawn=True
                )
            )
            ty = y + 18
            for note in notes[:3]:
                if ty < y + box_h - 4:
                    text_layer.append(
                        f'    <text x="{pad_l + 12}" y="{ty:.1f}" font-family="{font_h}" font-size="13.5" fill="{theme.primary_ink}">📌 {rich_svg_text(note[:wrap_chars])}</text>'
                    )
                    ty += 16
            y += box_h + 8

        elif blk.kind == "back_matter":
            nb = blk.payload["notebook"]
            items = [f"{k}: {v}" for k, v in list(nb.glossary.items())[:4]]
            box_h = min(max_y - y, 30.0 + max(1, len(items)) * 16.0)
            text_layer.append(
                f'    <text x="{pad_l}" y="{y + 18}" font-family="{font_h}" font-size="16" font-weight="700" fill="{theme.accent_primary}">Glossary &amp; Sources</text>'
            )
            ty = y + 34
            for it in items:
                if ty < y + box_h:
                    text_layer.append(
                        f'    <text x="{pad_l + 8}" y="{ty:.1f}" font-family="{font_b}" font-size="11" fill="{theme.primary_ink}">• {rich_svg_text(it[:wrap_chars])}</text>'
                    )
                    ty += 15
            y += box_h + 8

    svg_doc = "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{esc(notebook.title)} Page {page.page_number}">',
        '  <g id="layer-background">',
        *bg_layer,
        "  </g>",
        '  <g id="layer-images">',
        *image_layer,
        "  </g>",
        '  <g id="layer-diagrams">',
        *diagram_layer,
        "  </g>",
        '  <g id="layer-annotations">',
        *annotation_layer,
        "  </g>",
        '  <g id="layer-text">',
        *text_layer,
        "  </g>",
        "</svg>",
    ])
    try:
        ET.fromstring(svg_doc)
    except ET.ParseError as exc:
        raise RenderError(f"Generated page SVG {page.page_number} is invalid XML: {exc}") from exc
    return svg_doc


def render_svg_pages(
    notebook: Notebook,
    output_dir: Path,
    *,
    pages: list[RenderedPage] | None = None,
    filename_prefix: str = "page",
) -> list[Path]:
    """Render each paginated notebook page to an editable layered vector SVG (`page_NNN.svg`)."""
    resolved_pages = pages if pages is not None else paginate_notebook(notebook, embed_image_base64=True)
    hw = notebook.handwriting_style or resolve_handwriting_style(theme=notebook.theme)
    theme = resolve_theme(notebook.theme, notebook.custom_theme, handwriting_style=hw)

    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for page in resolved_pages:
        svg_str = _render_single_svg_page(notebook, page, theme, hw)
        out_path = output_dir / f"{filename_prefix}_{page.page_number:03d}.svg"
        out_path.write_text(svg_str, encoding="utf-8")
        paths.append(out_path)
    return paths
