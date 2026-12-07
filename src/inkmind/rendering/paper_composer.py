"""Paper-aware composition engine for InkMind 2.0.

Arranges handwritten explanations, generated raster illustrations (with separate
handwritten annotations), formulas, analogies, examples, diagrams, and margin
notes naturally on physical notebook paper—supporting Compact (default),
Descriptive, and Revision layouts.
"""

from __future__ import annotations

import base64
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from inkmind.handwriting.kinematics import (
    apply_sentence_kinematics_html,
    hand_drawn_arrow_svg,
    hand_drawn_underline_svg,
)
from inkmind.handwriting.profiles import resolve_handwriting_style
from inkmind.rendering.themes import ThemeSpec, resolve_theme
from inkmind.schemas.concept import Concept
from inkmind.schemas.diagram import Diagram
from inkmind.schemas.notebook import Notebook
from inkmind.schemas.visual import (
    ContentDensity,
    GeneratedAsset,
    HandwritingStyle,
    IllustrationPriority,
    PageFlowMode,
    VisualPlacement,
    VisualPlan,
    VisualType,
)

MM_TO_PX = 96.0 / 25.4


@dataclass
class PageBlock:
    """Atomic paper layout element assigned by the paper composition engine."""

    kind: str  # cover | chapter_header | section_header | spread_pair | compact_grid_pair | concept_core | formula | analogy | example | relationships | visual_plate | diagram | comparison_table | sticky_note | back_matter
    estimated_height_px: float
    payload: dict[str, Any]
    keep_with_next: bool = False
    concept_id: str | None = None
    margin_note_text: str | None = None


@dataclass
class RenderedPage:
    """A composed notebook page with spatial telemetry and margin track support."""

    page_number: int
    total_pages: int = 1
    chapter_title: str = ""
    section_heading: str = ""
    content_density: ContentDensity = ContentDensity.COMPACT
    blocks: list[PageBlock] = field(default_factory=list)
    used_height_px: float = 0.0
    available_height_px: float = 950.0

    @property
    def fill_ratio(self) -> float:
        return self.used_height_px / max(1.0, self.available_height_px)

    def to_metadata(self) -> dict[str, Any]:
        return {
            "page_number": self.page_number,
            "total_pages": self.total_pages,
            "chapter_title": self.chapter_title,
            "section_heading": self.section_heading,
            "content_density": self.content_density.value,
            "block_count": len(self.blocks),
            "used_height_px": round(self.used_height_px, 1),
            "available_height_px": round(self.available_height_px, 1),
            "fill_ratio": round(self.fill_ratio, 3),
        }


def _estimate_lines(text: str, chars_per_line: int) -> int:
    if not text:
        return 0
    return max(1, math.ceil(len(text.strip()) / max(18, chars_per_line)))


def _asset_to_img_src(asset: GeneratedAsset | None, *, embed_base64: bool) -> str | None:
    if asset is None or not asset.file_path:
        return None
    p = Path(asset.file_path)
    if not p.exists() or not p.is_file():
        return None
    if embed_base64:
        b64 = base64.b64encode(p.read_bytes()).decode("ascii")
        fmt = (asset.metadata.format or p.suffix.lstrip(".") or "png").lower()
        return f"data:image/{fmt};base64,{b64}"
    return p.as_uri()


def _extract_highlight_terms(concept: Concept) -> list[str]:
    terms: list[str] = [w for w in concept.name.split() if len(w) >= 4]
    for rel in concept.relationships[:3]:
        terms.extend(w for w in rel.target.split() if len(w) >= 4)
    return list(dict.fromkeys(terms))[:8]


def _build_visual_plate_payload(
    concept: Concept,
    *,
    theme: ThemeSpec,
    hw: HandwritingStyle,
    embed_image_base64: bool,
    idx_seed: str,
) -> dict[str, Any] | None:
    """Create renderable visual plate payload from a concept's `generated_asset` or `visual_plan`."""
    plan: VisualPlan | None = concept.visual_plan
    asset: GeneratedAsset | None = concept.generated_asset

    if asset is None and (plan is None or plan.priority == IllustrationPriority.NONE or plan.visual_type == VisualType.NONE):
        return None

    # If plan uses vector_diagram and concept already carries a Diagram, let diagram block handle it
    if plan and plan.visual_type == VisualType.VECTOR_DIAGRAM and concept.visuals:
        return None

    img_src = _asset_to_img_src(asset, embed_base64=embed_image_base64)
    subject = plan.subject if plan else (asset.concept_name if asset else concept.name)
    style = plan.style if plan else theme.illustration_style
    labels = list(asset.overlay_labels) if asset and asset.overlay_labels else (list(plan.labels) if plan else [])
    annotations = list(asset.overlay_annotations) if asset and asset.overlay_annotations else (list(plan.annotations) if plan else [])
    aspect_ratio = (asset.aspect_ratio if asset else None) or (plan.aspect_ratio if plan else "4:3")
    placement = (asset.placement if asset else None) or (plan.placement if plan else VisualPlacement.BESIDE_EXPLANATION)

    status = asset.status if asset else "pending_no_provider"
    error_reason = asset.metadata.error if asset else "Illustration not yet generated (pending visual pipeline or no provider configured)."
    is_mock = asset.metadata.is_mock if asset else False
    provider_label = asset.metadata.provider if asset else "none"

    return {
        "concept_id": concept.id,
        "concept_name": concept.name,
        "subject": subject,
        "style": style,
        "aspect_ratio": aspect_ratio,
        "placement": placement.value,
        "img_src": img_src,
        "file_path": asset.file_path if asset else None,
        "status": status,
        "is_mock": is_mock,
        "provider": provider_label,
        "error_reason": error_reason,
        "labels": labels,
        "annotations": annotations,
        "labels_html": [
            apply_sentence_kinematics_html(lbl, hw, seed=f"{idx_seed}_lbl_{i}")
            for i, lbl in enumerate(labels)
        ],
        "annotations_html": [
            apply_sentence_kinematics_html(ann, hw, seed=f"{idx_seed}_ann_{i}")
            for i, ann in enumerate(annotations)
        ],
        "arrow_svg": hand_drawn_arrow_svg(
            "left" if placement == VisualPlacement.BESIDE_EXPLANATION else "down",
            color=theme.accent_primary,
            seed=f"{idx_seed}_arr",
        ),
    }


def _enrich_block_kinematics(
    block: PageBlock,
    hw: HandwritingStyle,
    theme: ThemeSpec,
    seed: str,
) -> None:
    """Attach pre-computed kinematic handwriting HTML & SVG underlines/arrows to a block payload."""
    k = block.kind
    p = block.payload
    if k == "concept_core":
        c: Concept = p["concept"]
        terms = _extract_highlight_terms(c)
        p["name_underline_svg"] = hand_drawn_underline_svg(
            min(320.0, max(110.0, len(c.name) * 11.5)),
            color=theme.accent_primary,
            style=hw.underline_style,
            highlighter_color=theme.accent_highlight,
            seed=f"{seed}_ul",
        )
        p["definition_html"] = apply_sentence_kinematics_html(c.definition, hw, highlight_terms=terms, seed=f"{seed}_def")
        expl_override = p.get("explanation_text_override")
        p["explanation_html"] = apply_sentence_kinematics_html(
            str(expl_override) if expl_override is not None else c.explanation_text(),
            hw,
            highlight_terms=terms,
            seed=f"{seed}_exp",
        )
        if c.why_it_matters and p.get("split_role") != "head":
            p["why_html"] = apply_sentence_kinematics_html(c.why_it_matters, hw, seed=f"{seed}_why")
        if c.margin_note and p.get("split_role") != "head":
            p["margin_html"] = apply_sentence_kinematics_html(c.margin_note, hw, seed=f"{seed}_mrg")
    elif k == "analogy":
        a = p["analogy"]
        p["scenario_html"] = apply_sentence_kinematics_html(a.scenario, hw, seed=f"{seed}_sc")
        p["mapping_html"] = apply_sentence_kinematics_html(a.mapping, hw, seed=f"{seed}_mp")
        if a.limitations:
            p["limits_html"] = apply_sentence_kinematics_html(a.limitations, hw, seed=f"{seed}_lm")
    elif k == "example":
        ex = p["example"]
        p["desc_html"] = apply_sentence_kinematics_html(ex.description, hw, seed=f"{seed}_exd")
        p["steps_html"] = [
            apply_sentence_kinematics_html(st, hw, seed=f"{seed}_exs_{i}")
            for i, st in enumerate(ex.steps)
        ]
        if ex.result:
            p["result_html"] = apply_sentence_kinematics_html(ex.result, hw, seed=f"{seed}_exr")
    elif k == "section_header":
        sec = p["section"]
        p["heading_underline_svg"] = hand_drawn_underline_svg(
            min(420.0, max(140.0, len(sec.heading) * 11.5)),
            color=theme.accent_primary,
            style=hw.underline_style,
            highlighter_color=theme.accent_highlight,
            seed=f"{seed}_sh",
        )


def _split_text_at_sentence_boundary(text: str, target_chars: int) -> tuple[str, str] | None:
    """Split explanation text cleanly into `(head, tail)` at a natural sentence or word break."""
    cleaned = " ".join(text.strip().split())
    if len(cleaned) < 80 or target_chars < 40:
        return None
    sentences = [s.strip() for s in re.split(r"(?<=[.!?;])\s+", cleaned) if s.strip()]
    if len(sentences) >= 2:
        head_parts: list[str] = []
        cur_len = 0
        for idx, sent in enumerate(sentences):
            add_len = len(sent) + (1 if head_parts else 0)
            if cur_len + add_len <= target_chars or (idx == 0 and len(sent) <= int(target_chars * 1.18)):
                head_parts.append(sent)
                cur_len += add_len
            else:
                break
        if head_parts and len(head_parts) < len(sentences):
            head = " ".join(head_parts)
            tail = " ".join(sentences[len(head_parts) :])
            if len(head) >= 25 and len(tail) >= 25:
                return head, tail

    # Fallback: split cleanly on whitespace before target_chars
    cutoff = cleaned.rfind(" ", 28, min(len(cleaned) - 28, target_chars))
    if cutoff == -1:
        return None
    head = cleaned[:cutoff].strip()
    tail = cleaned[cutoff:].strip()
    if len(head) >= 25 and len(tail) >= 25:
        return head, tail
    return None


def _try_split_concept_core(
    blk: PageBlock,
    *,
    avail_h_px: float,
    chars_per_line: int,
    line_h_body: float,
    hw: HandwritingStyle,
    theme: ThemeSpec,
) -> tuple[PageBlock, PageBlock] | None:
    """Split an indivisible `concept_core` into `(head_block, cont_block)` to minimize page blank space."""
    if blk.kind != "concept_core" or blk.payload.get("split_role") is not None:
        return None
    c: Concept = blk.payload["concept"]
    expl_text = str(blk.payload.get("explanation_text_override") or c.explanation_text())
    def_lines = _estimate_lines(f"Definition: {c.definition}", chars_per_line)
    # Fixed height for header + wavy underline + highlighted definition + padding + cont cue
    head_fixed_h = 46.0 + def_lines * (line_h_body + 1.0) + 20.0
    avail_expl_h = avail_h_px - head_fixed_h
    if avail_expl_h < 2.0 * line_h_body:
        return None

    avail_lines = max(2, int(avail_expl_h // line_h_body))
    target_chars = max(45, int(avail_lines * chars_per_line * 0.90))
    split = _split_text_at_sentence_boundary(expl_text, target_chars)
    if split is None:
        return None
    head_text, tail_text = split

    head_h = head_fixed_h + _estimate_lines(head_text, chars_per_line) * line_h_body
    if head_h > avail_h_px:
        return None

    tail_why_h = _estimate_lines(f"Why it matters: {c.why_it_matters}", chars_per_line) * line_h_body if c.why_it_matters else 0.0
    tail_margin_h = (22.0 + _estimate_lines(c.margin_note or "", chars_per_line) * 16.0) if c.margin_note else 0.0
    cont_h = 34.0 + _estimate_lines(tail_text, chars_per_line) * line_h_body + tail_why_h + tail_margin_h

    seed = f"split_{c.id}"
    head_payload = {
        **blk.payload,
        "split_role": "head",
        "explanation_text_override": head_text,
    }
    head_blk = PageBlock(
        kind="concept_core",
        estimated_height_px=head_h,
        payload=head_payload,
        concept_id=blk.concept_id,
        margin_note_text=None,
    )
    _enrich_block_kinematics(head_blk, hw, theme, f"{seed}_h")

    cont_payload = {
        **blk.payload,
        "split_role": "cont",
        "explanation_text_override": tail_text,
    }
    cont_blk = PageBlock(
        kind="concept_core",
        estimated_height_px=cont_h,
        payload=cont_payload,
        concept_id=blk.concept_id,
        margin_note_text=blk.margin_note_text,
    )
    _enrich_block_kinematics(cont_blk, hw, theme, f"{seed}_t")
    return head_blk, cont_blk


def compose_notebook_pages(
    notebook: Notebook,
    *,
    embed_image_base64: bool = False,
) -> list[RenderedPage]:
    """Compose `notebook` into density-aware, paper-savvy `RenderedPage`s."""
    layout = notebook.page_layout
    density = notebook.content_density or layout.content_density or ContentDensity.COMPACT
    hw = notebook.handwriting_style or resolve_handwriting_style(theme=notebook.theme)
    theme = resolve_theme(notebook.theme, notebook.custom_theme, handwriting_style=hw)

    page_w_px = layout.width_mm * MM_TO_PX
    page_h_px = layout.height_mm * MM_TO_PX
    content_w_px = max(280.0, page_w_px - (layout.margin_left_mm + layout.margin_right_mm) * MM_TO_PX)
    header_footer_px = 46.0 if density == ContentDensity.COMPACT else 56.0
    usable_h_px = max(320.0, page_h_px - (layout.margin_top_mm + layout.margin_bottom_mm) * MM_TO_PX - header_footer_px)

    # Compact uses higher paper efficiency (91% safe DOM cap when minimizing blank space); descriptive breathes more (87%)
    minimize_blank = bool(getattr(layout, "minimize_blank_space", True))
    flow_mode = getattr(layout, "page_flow", PageFlowMode.CONTINUOUS)
    continuous_flow = (flow_mode == PageFlowMode.CONTINUOUS and minimize_blank)

    if density == ContentDensity.COMPACT:
        budget_h_px = usable_h_px * (0.91 if continuous_flow else 0.89)
        line_h_body = 17.5
        block_gap_px = 8.0
        chars_per_line = max(50, int(content_w_px / 7.2))
    elif density == ContentDensity.REVISION:
        budget_h_px = usable_h_px * (0.92 if continuous_flow else 0.90)
        line_h_body = 16.5
        block_gap_px = 7.0
        chars_per_line = max(54, int(content_w_px / 6.9))
    else:
        budget_h_px = usable_h_px * (0.88 if continuous_flow else 0.86)
        line_h_body = 19.5
        block_gap_px = 11.0
        chars_per_line = max(48, int(content_w_px / 7.8))

    blocks: list[PageBlock] = []

    # 1. Cover / Notebook Masthead (slim & organic in compact mode, richer in descriptive)
    obj_lines = len(notebook.learning_objectives)
    if density == ContentDensity.COMPACT:
        cover_h = 98.0 + min(3, obj_lines) * 19.0
    elif density == ContentDensity.REVISION:
        cover_h = 74.0
    else:
        cover_h = 120.0 + obj_lines * 21.0 + (24.0 if notebook.prerequisites else 0.0)
    blocks.append(
        PageBlock(
            kind="cover",
            estimated_height_px=min(budget_h_px * 0.45, cover_h),
            payload={"notebook": notebook, "density": density.value},
        )
    )

    # 2. Chapters -> Sections -> Paper-aware spreads
    for ch_idx, chapter in enumerate(notebook.chapters, start=1):
        ch_h = (36.0 if density == ContentDensity.COMPACT else 56.0) + (
            _estimate_lines(chapter.overview or "", chars_per_line) * (line_h_body - 1.0)
            if density == ContentDensity.DESCRIPTIVE or chapter.overview
            else 0.0
        )
        blocks.append(
            PageBlock(
                kind="chapter_header",
                estimated_height_px=ch_h,
                payload={"chapter": chapter, "chapter_number": ch_idx},
                keep_with_next=True,
            )
        )

        for sec_idx, section in enumerate(chapter.sections, start=1):
            sec_h = (32.0 if density == ContentDensity.COMPACT else 44.0) + (
                18.0 if (section.learning_objective and density == ContentDensity.DESCRIPTIVE) else 0.0
            )
            sec_blk = PageBlock(
                kind="section_header",
                estimated_height_px=sec_h,
                payload={
                    "section": section,
                    "chapter_title": chapter.title,
                    "section_heading": section.heading,
                    "section_number": sec_idx,
                },
                keep_with_next=True,
            )
            _enrich_block_kinematics(sec_blk, hw, theme, f"s_{ch_idx}_{sec_idx}")
            blocks.append(sec_blk)

            for c_idx, concept in enumerate(section.concepts):
                seed_prefix = f"c_{ch_idx}_{sec_idx}_{c_idx}"
                expl_text = concept.explanation_text()

                visual_plate = _build_visual_plate_payload(
                    concept,
                    theme=theme,
                    hw=hw,
                    embed_image_base64=embed_image_base64,
                    idx_seed=seed_prefix,
                )

                # In COMPACT mode, keep explanations crisp and pair beside_explanation visuals!
                core_cpl = int(chars_per_line * 0.54) if (visual_plate and visual_plate["placement"] == "beside_explanation" and density == ContentDensity.COMPACT) else chars_per_line
                core_h = (
                    40.0
                    + _estimate_lines(concept.definition, core_cpl) * line_h_body
                    + _estimate_lines(expl_text, core_cpl) * line_h_body
                    + (_estimate_lines(concept.why_it_matters or "", core_cpl) * (line_h_body - 1.5))
                )

                core_block = PageBlock(
                    kind="concept_core",
                    estimated_height_px=min(budget_h_px * 0.65, core_h),
                    payload={
                        "concept": concept,
                        "chapter_title": chapter.title,
                        "section_heading": section.heading,
                    },
                    concept_id=concept.id,
                    margin_note_text=concept.margin_note,
                )
                _enrich_block_kinematics(core_block, hw, theme, seed_prefix)

                # Decide placement: BESIDE_EXPLANATION creates an integrated two-column spread_pair!
                if visual_plate is not None and (
                    visual_plate["placement"] == VisualPlacement.BESIDE_EXPLANATION.value
                    or (density == ContentDensity.COMPACT and visual_plate["placement"] != VisualPlacement.FULL_WIDTH.value)
                ):
                    plate_h = 245.0 if density == ContentDensity.COMPACT else 290.0
                    pair_h = min(budget_h_px * 0.72, max(core_block.estimated_height_px, plate_h) + 22.0)
                    blocks.append(
                        PageBlock(
                            kind="spread_pair",
                            estimated_height_px=pair_h,
                            payload={
                                "left": core_block.payload,
                                "right_visual": visual_plate,
                                "chapter_title": chapter.title,
                                "section_heading": section.heading,
                                "concept": concept,
                            },
                            concept_id=concept.id,
                            margin_note_text=concept.margin_note,
                        )
                    )
                else:
                    if visual_plate is not None and visual_plate["placement"] == VisualPlacement.ABOVE_EXPLANATION.value:
                        plate_h = 210.0 if density == ContentDensity.COMPACT else 290.0
                        blocks.append(
                            PageBlock(
                                kind="visual_plate",
                                estimated_height_px=plate_h,
                                payload={
                                    "visual": visual_plate,
                                    "chapter_title": chapter.title,
                                    "section_heading": section.heading,
                                },
                                concept_id=concept.id,
                            )
                        )
                    blocks.append(core_block)
                    if visual_plate is not None and visual_plate["placement"] != VisualPlacement.ABOVE_EXPLANATION.value:
                        plate_h = 210.0 if density == ContentDensity.COMPACT else 305.0
                        blocks.append(
                            PageBlock(
                                kind="visual_plate",
                                estimated_height_px=plate_h,
                                payload={
                                    "visual": visual_plate,
                                    "chapter_title": chapter.title,
                                    "section_heading": section.heading,
                                },
                                concept_id=concept.id,
                            )
                        )

                # Secondary concept blocks: Formulas, Analogies, Examples, Relationships
                secondary_blocks: list[PageBlock] = []
                for f_idx, formula in enumerate(concept.formulas):
                    var_rows = len(formula.variables)
                    f_h = 54.0 + var_rows * 17.0 + (_estimate_lines(formula.derivation_note or "", chars_per_line) * 16.0)
                    secondary_blocks.append(
                        PageBlock(
                            kind="formula",
                            estimated_height_px=min(budget_h_px * 0.48, f_h),
                            payload={
                                "formula": formula,
                                "concept_name": concept.name,
                                "chapter_title": chapter.title,
                                "section_heading": section.heading,
                            },
                            concept_id=concept.id,
                        )
                    )

                if concept.analogy is not None and density != ContentDensity.REVISION:
                    a_h = (
                        48.0
                        + _estimate_lines(concept.analogy.scenario, chars_per_line) * (line_h_body - 1.0)
                        + _estimate_lines(concept.analogy.mapping, chars_per_line) * (line_h_body - 1.0)
                        + _estimate_lines(concept.analogy.limitations or "", chars_per_line) * (line_h_body - 2.0)
                    )
                    ab = PageBlock(
                        kind="analogy",
                        estimated_height_px=min(budget_h_px * 0.48, a_h),
                        payload={
                            "analogy": concept.analogy,
                            "concept_name": concept.name,
                            "chapter_title": chapter.title,
                            "section_heading": section.heading,
                        },
                        concept_id=concept.id,
                    )
                    _enrich_block_kinematics(ab, hw, theme, f"{seed_prefix}_an")
                    secondary_blocks.append(ab)

                for e_idx, ex in enumerate(concept.examples):
                    code_lines = len(ex.code.splitlines()) if ex.code else 0
                    ex_h = (
                        50.0
                        + _estimate_lines(ex.description, chars_per_line) * (line_h_body - 1.0)
                        + sum(_estimate_lines(st, chars_per_line) * (line_h_body - 1.0) for st in ex.steps)
                        + code_lines * 16.0
                        + (22.0 if ex.result else 0.0)
                    )
                    eb = PageBlock(
                        kind="example",
                        estimated_height_px=min(budget_h_px * 0.65, ex_h),
                        payload={
                            "example": ex,
                            "concept_name": concept.name,
                            "chapter_title": chapter.title,
                            "section_heading": section.heading,
                        },
                        concept_id=concept.id,
                    )
                    _enrich_block_kinematics(eb, hw, theme, f"{seed_prefix}_ex_{e_idx}")
                    secondary_blocks.append(eb)

                rel_block: PageBlock | None = None
                if concept.relationships or concept.key_takeaway or concept.memory_anchors:
                    rel_count = len(concept.relationships)
                    anchor_lines = 0
                    if concept.memory_anchors:
                        anchor_lines = (
                            len(concept.memory_anchors.key_takeaways)
                            + len(concept.memory_anchors.common_misconceptions)
                            + len(concept.memory_anchors.confused_terms)
                        )
                    rel_h = 36.0 + rel_count * 20.0 + anchor_lines * 20.0 + (30.0 if concept.key_takeaway else 0.0)
                    rel_block = PageBlock(
                        kind="relationships",
                        estimated_height_px=min(budget_h_px * 0.50, rel_h),
                        payload={
                            "concept": concept,
                            "chapter_title": chapter.title,
                            "section_heading": section.heading,
                        },
                        concept_id=concept.id,
                    )
                    if density in {ContentDensity.COMPACT, ContentDensity.REVISION} and rel_block.estimated_height_px < budget_h_px * 0.36:
                        secondary_blocks.append(rel_block)
                        rel_block = None

                # In COMPACT or REVISION mode, pair compatible side-by-side blocks (e.g. Formula + Analogy, Analogy + Connections)!
                if density in {ContentDensity.COMPACT, ContentDensity.REVISION} and len(secondary_blocks) >= 2:
                    i = 0
                    while i < len(secondary_blocks):
                        if i + 1 < len(secondary_blocks) and (
                            secondary_blocks[i].estimated_height_px < budget_h_px * 0.36
                            and secondary_blocks[i + 1].estimated_height_px < budget_h_px * 0.36
                        ):
                            left_b = secondary_blocks[i]
                            right_b = secondary_blocks[i + 1]
                            blocks.append(
                                PageBlock(
                                    kind="compact_grid_pair",
                                    estimated_height_px=max(left_b.estimated_height_px, right_b.estimated_height_px) + 20.0,
                                    payload={
                                        "left_block": left_b,
                                        "right_block": right_b,
                                        "chapter_title": chapter.title,
                                        "section_heading": section.heading,
                                    },
                                    concept_id=concept.id,
                                )
                            )
                            i += 2
                        else:
                            blocks.append(secondary_blocks[i])
                            i += 1
                else:
                    blocks.extend(secondary_blocks)

                if rel_block is not None:
                    blocks.append(rel_block)

                for vis in concept.visuals:
                    diag_obj = vis if isinstance(vis, Diagram) else (Diagram.model_validate(vis) if isinstance(vis, dict) else None)
                    if diag_obj and diag_obj.svg_content:
                        meta_w = diag_obj.metadata.width if diag_obj.metadata else 760
                        meta_h = diag_obj.metadata.height if diag_obj.metadata else 380
                        svg_css_cap = 195.0 if density == ContentDensity.COMPACT else (185.0 if density == ContentDensity.REVISION else 360.0)
                        max_diag_h = budget_h_px * (0.36 if density == ContentDensity.COMPACT else 0.60)
                        natural_svg_h = min(svg_css_cap, (meta_h / max(1, meta_w)) * content_w_px)
                        cap_h = 24.0 if diag_obj.caption else 0.0
                        scaled_h = min(max_diag_h, natural_svg_h + 18.0 + cap_h)
                        blocks.append(
                            PageBlock(
                                kind="diagram",
                                estimated_height_px=scaled_h,
                                payload={"diagram": diag_obj, "chapter_title": chapter.title, "section_heading": section.heading},
                                concept_id=concept.id,
                            )
                        )

            for table in section.comparison_tables:
                t_h = 56.0 + len(table.rows) * 26.0
                blocks.append(
                    PageBlock(
                        kind="comparison_table",
                        estimated_height_px=min(budget_h_px * 0.65, t_h),
                        payload={"table": table, "chapter_title": chapter.title, "section_heading": section.heading},
                    )
                )

            for diag in section.diagrams:
                if diag.svg_content:
                    meta_w = diag.metadata.width if diag.metadata else 760
                    meta_h = diag.metadata.height if diag.metadata else 380
                    svg_css_cap = 195.0 if density == ContentDensity.COMPACT else (185.0 if density == ContentDensity.REVISION else 360.0)
                    max_diag_h = budget_h_px * (0.36 if density == ContentDensity.COMPACT else 0.60)
                    natural_svg_h = min(svg_css_cap, (meta_h / max(1, meta_w)) * content_w_px)
                    cap_h = 24.0 if diag.caption else 0.0
                    scaled_h = min(max_diag_h, natural_svg_h + 18.0 + cap_h)
                    blocks.append(
                        PageBlock(
                            kind="diagram",
                            estimated_height_px=scaled_h,
                            payload={"diagram": diag, "chapter_title": chapter.title, "section_heading": section.heading},
                        )
                    )

            if section.sticky_notes:
                sn_h = 36.0 + len(section.sticky_notes) * 20.0
                blocks.append(
                    PageBlock(
                        kind="sticky_note",
                        estimated_height_px=sn_h,
                        payload={"notes": section.sticky_notes, "chapter_title": chapter.title, "section_heading": section.heading},
                    )
                )

    # 3. Back matter (Glossary, Sources, Uncertainties)
    if notebook.glossary or (layout.show_source_references and notebook.sources) or notebook.uncertainties:
        bm_h = 58.0 + len(notebook.glossary) * 20.0 + len(notebook.sources) * 18.0 + len(notebook.uncertainties) * 20.0
        blocks.append(
            PageBlock(
                kind="back_matter",
                estimated_height_px=min(budget_h_px * 0.72, bm_h),
                payload={"notebook": notebook},
            )
        )

    # Pack blocks into pages respecting keep_with_next & paper height budget
    pages: list[RenderedPage] = []
    current = RenderedPage(
        page_number=1,
        available_height_px=usable_h_px,
        content_density=density,
    )

    idx = 0
    while idx < len(blocks):
        blk = blocks[idx]
        # Sum chained keep_with_next headers (e.g. chapter_header -> section_header -> first block)
        gap_count = 1 if current.blocks else 0
        needed = blk.estimated_height_px + gap_count * block_gap_px
        j = idx
        while blocks[j].keep_with_next and j + 1 < len(blocks):
            j += 1
            needed += blocks[j].estimated_height_px + block_gap_px

        if current.blocks and (current.used_height_px + needed > budget_h_px):
            # Continuous topic flow: start the next concept in remaining space on this page & continue on next!
            did_split = False
            if continuous_flow and blocks[j].kind == "concept_core":
                headers_h = sum(blocks[k].estimated_height_px + block_gap_px for k in range(idx, j))
                avail_for_target = (budget_h_px - current.used_height_px) - (1 if current.blocks else 0) * block_gap_px - headers_h
                split_pair = _try_split_concept_core(
                    blocks[j],
                    avail_h_px=avail_for_target,
                    chars_per_line=chars_per_line,
                    line_h_body=line_h_body,
                    hw=hw,
                    theme=theme,
                )
                if split_pair is not None:
                    head_blk, cont_blk = split_pair
                    blocks[j : j + 1] = [head_blk, cont_blk]
                    did_split = True

            if not did_split:
                pages.append(current)
                current = RenderedPage(
                    page_number=len(pages) + 1,
                    available_height_px=usable_h_px,
                    content_density=density,
                    chapter_title=str(blk.payload.get("chapter_title", current.chapter_title)),
                    section_heading=str(blk.payload.get("section_heading", "")),
                )

        current.blocks.append(blk)
        current.used_height_px += blk.estimated_height_px + (block_gap_px if len(current.blocks) > 1 else 0.0)
        if "chapter_title" in blk.payload:
            current.chapter_title = str(blk.payload["chapter_title"])
        if "section_heading" in blk.payload:
            current.section_heading = str(blk.payload["section_heading"])
        elif blk.kind == "chapter_header":
            current.chapter_title = blk.payload["chapter"].title
        elif blk.kind == "section_header":
            current.section_heading = blk.payload["section"].heading
        idx += 1

    if current.blocks:
        pages.append(current)

    total = len(pages)
    for p in pages:
        p.total_pages = total
    return pages
