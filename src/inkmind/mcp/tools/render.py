"""MCP tool implementation: render_notes."""

from __future__ import annotations

from typing import Any

from inkmind.config import InkMindSettings
from inkmind.rendering.engine import render_notebook
from inkmind.schemas.notebook import Notebook, PageLayout, PageSize, ThemeName


def run_render_notes(
    notebook: dict[str, Any],
    *,
    theme: str | None = None,
    page_size: str | None = None,
    width_mm: float | None = None,
    height_mm: float | None = None,
    dpi: int | None = None,
    show_page_numbers: bool | None = None,
    show_source_references: bool | None = None,
    embed_html_assets: bool = False,
    settings: InkMindSettings | None = None,
) -> dict[str, Any]:
    """Render structured notes into paginated pages, HTML, SVG assets, and Markdown."""
    cfg = settings or InkMindSettings()
    nb = Notebook.model_validate(notebook)

    layout = nb.page_layout.model_copy()
    if page_size:
        ps = PageSize(page_size)
        layout = PageLayout(
            page_size=ps,
            width_mm=width_mm if (ps == PageSize.CUSTOM and width_mm) else layout.width_mm,
            height_mm=height_mm if (ps == PageSize.CUSTOM and height_mm) else layout.height_mm,
            dpi=dpi or layout.dpi,
            show_page_numbers=layout.show_page_numbers if show_page_numbers is None else show_page_numbers,
            show_source_references=layout.show_source_references if show_source_references is None else show_source_references,
        )
        if ps != PageSize.CUSTOM:
            # Re-apply preset dimensions cleanly
            layout = PageLayout(
                page_size=ps,
                dpi=dpi or layout.dpi,
                show_page_numbers=layout.show_page_numbers,
                show_source_references=layout.show_source_references,
            )
    else:
        if width_mm is not None:
            layout.width_mm = width_mm
        if height_mm is not None:
            layout.height_mm = height_mm
        if dpi is not None:
            layout.dpi = dpi
        if show_page_numbers is not None:
            layout.show_page_numbers = show_page_numbers
        if show_source_references is not None:
            layout.show_source_references = show_source_references

    theme_enum = ThemeName((theme or nb.theme.value or cfg.default_theme).lower())
    bundle = render_notebook(
        nb,
        theme=theme_enum,
        page_layout=layout,
        embed_html_assets=embed_html_assets,
    )
    return {
        "notebook": bundle.notebook.model_dump(mode="json"),
        "pages": bundle.metadata.get("pages", []),
        "html": bundle.interactive_html,
        "svg_assets": bundle.svg_assets,
        "markdown": bundle.markdown,
        "metadata": bundle.metadata,
    }
