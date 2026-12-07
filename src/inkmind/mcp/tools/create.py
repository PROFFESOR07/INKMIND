"""MCP tool implementation: create_notebook (InkMind 2.0 end-to-end orchestration)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from inkmind.config import InkMindSettings
from inkmind.exporters.exporter import export_notebook
from inkmind.extraction.base import extract_multiple
from inkmind.handwriting.profiles import resolve_handwriting_style
from inkmind.imaging.manager import ImageGenerationManager
from inkmind.imaging.providers import get_image_provider
from inkmind.intelligence.analyse import analyse_content
from inkmind.intelligence.llm_provider import get_llm_provider
from inkmind.intelligence.note_composer import compose_notes
from inkmind.intelligence.quality import validate_notebook
from inkmind.intelligence.visual_planner import create_visual_plan_for_notebook
from inkmind.rendering.engine import render_notebook
from inkmind.schemas.notebook import (
    ExtractedDocument,
    LearnerLevel,
    NoteMode,
    PageLayout,
    PageSize,
    ThemeName,
)
from inkmind.schemas.visual import (
    ContentDensity,
    HandwritingStyle,
    PageFlowMode,
    PageOrientation,
)


def run_create_notebook(
    sources: list[str] | str,
    *,
    is_raw_text: bool = False,
    formats: list[str] | None = None,
    export_formats: list[str] | None = None,
    theme: str | None = None,
    content_density: str | None = None,
    image_generation: bool = True,
    image_provider: str | None = None,
    image_quality: str | None = None,
    handwriting_style: dict[str, Any] | str | None = None,
    learner_level: str | None = None,
    note_mode: str = "comprehensive",
    page_size: str | None = None,
    orientation: str | None = None,
    page_flow: str | None = None,
    minimize_blank_space: bool | None = None,
    include_optional_illustrations: bool = False,
    output_dir: str | None = None,
    base_name: str | None = None,
    title: str | None = None,
    subject: str | None = None,
    additional_instructions: str | None = None,
    structured_notes: dict[str, Any] | None = None,
    enable_ocr: bool | None = None,
    run_vision_review: bool = False,
    settings: InkMindSettings | None = None,
) -> dict[str, Any]:
    """Coordinate extraction, analysis, note composition, visual planning, image generation, handwriting, rendering, export, and QA."""
    cfg = settings or InkMindSettings()
    llm = get_llm_provider(cfg)

    source_list = [sources] if isinstance(sources, str) else list(sources)
    warnings: list[str] = []
    docs: list[ExtractedDocument] = []

    if is_raw_text:
        from inkmind.extraction.base import extract_document

        for idx, raw in enumerate(source_list, start=1):
            doc = extract_document(
                raw,
                source_id=f"topic_{idx}",
                is_raw_text=True,
                source_name=f"topic_{idx}.txt",
                settings=cfg,
            )
            docs.append(doc)
            warnings.extend(doc.warnings)
    elif source_list:
        docs = extract_multiple(source_list, enable_ocr=enable_ocr, settings=cfg)
        for d in docs:
            warnings.extend(d.warnings)

    lvl = LearnerLevel(learner_level.lower()) if learner_level else None
    mode = NoteMode(note_mode.lower())
    theme_enum = ThemeName((theme or cfg.default_theme).lower())
    density_enum = ContentDensity((content_density or cfg.default_content_density or "compact").lower())
    ps_enum = PageSize(page_size or cfg.default_page_size)
    orient_enum = (
        PageOrientation(orientation.lower())
        if orientation
        else (PageOrientation.LANDSCAPE if ps_enum == PageSize.A4_LANDSCAPE else PageOrientation.PORTRAIT)
    )
    layout = PageLayout.model_validate(
        {
            "page_size": ps_enum.value,
            "orientation": orient_enum.value,
            "content_density": density_enum.value,
            "page_flow": PageFlowMode((page_flow or cfg.default_page_flow or "continuous").lower()).value,
            "minimize_blank_space": cfg.minimize_blank_space if minimize_blank_space is None else bool(minimize_blank_space),
            "dpi": cfg.default_dpi,
        }
    )

    parsed_hw: HandwritingStyle | str | None = (
        HandwritingStyle.model_validate(handwriting_style)
        if isinstance(handwriting_style, dict)
        else handwriting_style
    )
    resolved_hw = resolve_handwriting_style(parsed_hw, theme=theme_enum)

    analysis = (
        analyse_content(docs, learner_level=lvl, subject=subject, depth_preference=mode, llm_provider=llm)
        if docs
        else None
    )
    notebook = compose_notes(
        docs or None,
        analysis=analysis,
        structured_notes=structured_notes,
        learner_level=lvl,
        note_mode=mode,
        theme=theme_enum,
        page_layout=layout,
        instructions=additional_instructions,
        title=title,
        subject=subject,
        llm_provider=llm,
    )
    notebook.content_density = density_enum
    notebook.handwriting_style = resolved_hw

    # Stage 2.0 Visual Planning & Raster Illustration Generation
    notebook, visual_plans = create_visual_plan_for_notebook(
        notebook,
        include_optional=include_optional_illustrations,
    )
    provider = get_image_provider(cfg, provider_override=image_provider)
    img_manager = ImageGenerationManager(provider=provider, settings=cfg)
    img_status = img_manager.populate_notebook_illustrations(
        notebook,
        enabled=image_generation,
        quality=image_quality,
    )
    raw_img_warnings = img_status.get("warnings") or []
    if isinstance(raw_img_warnings, list):
        warnings.extend(str(w) for w in raw_img_warnings)

    bundle = render_notebook(
        notebook,
        theme=theme_enum,
        page_layout=layout,
        content_density=density_enum,
        handwriting_style=resolved_hw,
        embed_html_assets=True,
    )
    target_out = output_dir or str(cfg.output_dir)
    fmt_list = export_formats or formats or ["pdf", "png", "svg", "html", "markdown"]

    exported = export_notebook(
        bundle,
        formats=fmt_list,
        output_dir=target_out,
        base_name=base_name,
        settings=cfg,
    )

    report = validate_notebook(
        bundle.notebook,
        source_documents=docs or None,
        rendered_pages=bundle.pages,
        rendered_html=bundle.interactive_html,
        export_paths=exported,
        run_vision_review=run_vision_review,
        settings=cfg,
    )

    serialized_exports: dict[str, str | list[str]] = {}
    for fmt, val in exported.items():
        if isinstance(val, list):
            serialized_exports[fmt] = [str(Path(p)) for p in val]
        else:
            serialized_exports[fmt] = str(Path(val))

    for issue in report.issues:
        warnings.append(f"[{issue.severity.value.upper()}] {issue.message}")

    return {
        "notebook": bundle.notebook.model_dump(mode="json"),
        "exports": serialized_exports,
        "visual_plans": visual_plans,
        "image_generation": img_status,
        "quality_report": report.model_dump(mode="json"),
        "processing_summary": {
            "sources_processed": len(docs),
            "chapters": len(bundle.notebook.chapters),
            "concepts": len(bundle.notebook.all_concepts()),
            "diagrams": len(bundle.notebook.all_diagrams()),
            "raster_illustrations_generated": img_status.get("generated", 0),
            "pending_illustrations": img_status.get("pending", 0),
            "pages_rendered": len(bundle.pages),
            "theme": bundle.notebook.theme.value,
            "content_density": bundle.notebook.content_density.value,
            "handwriting_profile": resolved_hw.profile,
            "validation_passed": report.passed,
            "validation_score": report.score,
        },
        "warnings": list(dict.fromkeys(warnings)),
    }
