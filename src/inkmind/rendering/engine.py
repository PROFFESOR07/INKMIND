"""Unified InkMind 2.0 rendering orchestrator."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from inkmind.diagrams.dispatcher import generate_diagram_for_spec
from inkmind.handwriting.profiles import resolve_handwriting_style
from inkmind.rendering.html_renderer import render_html
from inkmind.rendering.markdown_renderer import render_markdown
from inkmind.rendering.pagination import RenderedPage, paginate_notebook
from inkmind.rendering.themes import resolve_theme
from inkmind.schemas.diagram import Diagram
from inkmind.schemas.notebook import Notebook, PageLayout, ThemeName
from inkmind.schemas.visual import ContentDensity, HandwritingStyle


@dataclass
class RenderedNotebookBundle:
    """Intermediate rendered notebook artifact consumed by exporters and validation."""

    notebook: Notebook
    pages: list[RenderedPage]
    interactive_html: str
    paged_html: str
    markdown: str
    svg_assets: dict[str, str] = field(default_factory=dict)
    raster_assets: dict[str, Path] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)


def render_notebook(
    notebook: Notebook,
    *,
    theme: ThemeName | str | None = None,
    page_layout: PageLayout | None = None,
    content_density: ContentDensity | str | None = None,
    handwriting_style: HandwritingStyle | str | None = None,
    embed_html_assets: bool = True,
) -> RenderedNotebookBundle:
    """Deterministically compose and render a `Notebook` into HTML, Markdown, and assets."""
    updated = notebook.model_copy(deep=True)
    if theme is not None:
        updated.theme = theme if isinstance(theme, ThemeName) else ThemeName(str(theme).lower())
    if content_density is not None:
        updated.content_density = (
            content_density
            if isinstance(content_density, ContentDensity)
            else ContentDensity(str(content_density).lower())
        )
    if page_layout is not None:
        updated.page_layout = page_layout
    updated.page_layout.content_density = updated.content_density

    hw = resolve_handwriting_style(handwriting_style or updated.handwriting_style, theme=updated.theme)
    updated.handwriting_style = hw
    theme_spec = resolve_theme(updated.theme, updated.custom_theme, handwriting_style=hw)

    # Collect raster assets + ensure every vector Diagram has SVG generated in active theme
    svg_assets: dict[str, str] = {}
    raster_assets: dict[str, Path] = {}
    for ch in updated.chapters:
        for sec in ch.sections:
            for idx, diag in enumerate(sec.diagrams):
                rendered_diag = generate_diagram_for_spec(diag, style=theme_spec.name)
                sec.diagrams[idx] = rendered_diag
                if rendered_diag.svg_content:
                    svg_assets[rendered_diag.id] = rendered_diag.svg_content
            for concept in sec.concepts:
                if concept.generated_asset and concept.generated_asset.file_path:
                    p = Path(concept.generated_asset.file_path)
                    if p.exists():
                        raster_assets[concept.generated_asset.id] = p
                new_vis = []
                for vis in concept.visuals:
                    if isinstance(vis, Diagram):
                        rd = generate_diagram_for_spec(vis, style=theme_spec.name)
                        new_vis.append(rd)
                        if rd.svg_content:
                            svg_assets[rd.id] = rd.svg_content
                    else:
                        new_vis.append(vis)
                concept.visuals = new_vis

    interactive_pages = paginate_notebook(updated, embed_image_base64=embed_html_assets)
    paged_pages = paginate_notebook(updated, embed_image_base64=False)

    interactive_html = render_html(
        updated,
        pages=interactive_pages,
        mode="interactive",
        embed_assets=embed_html_assets,
    )
    paged_html = render_html(
        updated,
        pages=paged_pages,
        mode="paged",
        embed_assets=False,
    )
    markdown = render_markdown(updated)

    page_meta = [p.to_metadata() for p in paged_pages]
    return RenderedNotebookBundle(
        notebook=updated,
        pages=paged_pages,
        interactive_html=interactive_html,
        paged_html=paged_html,
        markdown=markdown,
        svg_assets=svg_assets,
        raster_assets=raster_assets,
        metadata={
            "theme": theme_spec.name,
            "content_density": updated.content_density.value,
            "handwriting_profile": hw.profile,
            "handwriting_backend": hw.backend.value,
            "page_size": updated.page_layout.page_size.value,
            "orientation": updated.page_layout.orientation.value,
            "width_mm": updated.page_layout.width_mm,
            "height_mm": updated.page_layout.height_mm,
            "page_count": len(paged_pages),
            "pages": page_meta,
            "diagram_count": len(svg_assets),
            "raster_asset_count": len(raster_assets),
        },
    )
