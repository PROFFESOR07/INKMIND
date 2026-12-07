"""MCP tool implementation: compose_page."""

from __future__ import annotations

from typing import Any

from inkmind.rendering.engine import render_notebook
from inkmind.schemas.notebook import Notebook, PageLayout, PageSize, ThemeName
from inkmind.schemas.visual import (
    ContentDensity,
    HandwritingStyle,
    PageFlowMode,
    PageOrientation,
)


def run_compose_page(
    notebook: dict[str, Any],
    *,
    content_density: str | None = None,
    theme: str | None = None,
    page_size: str | None = None,
    orientation: str | None = None,
    page_flow: str | None = None,
    minimize_blank_space: bool | None = None,
    handwriting_style: dict[str, Any] | str | None = None,
) -> dict[str, Any]:
    """Arrange text, generated illustrations, diagrams, and annotations into a paper layout."""
    nb = Notebook.model_validate(notebook)
    layout = nb.page_layout.model_copy()

    if content_density:
        nb.content_density = ContentDensity(content_density.lower())
        layout.content_density = nb.content_density
    if page_size:
        layout.page_size = PageSize(page_size)
    if orientation or page_size or content_density or page_flow or minimize_blank_space is not None:
        flow_str = (page_flow or layout.page_flow.value).lower()
        min_blank = layout.minimize_blank_space if minimize_blank_space is None else bool(minimize_blank_space)
        layout = PageLayout.model_validate(
            {
                "page_size": layout.page_size.value,
                "orientation": layout.orientation.value,
                "content_density": nb.content_density.value,
                "page_flow": PageFlowMode(flow_str).value,
                "minimize_blank_space": min_blank,
                "dpi": layout.dpi,
            }
        )

    parsed_hw: HandwritingStyle | str | None = (
        HandwritingStyle.model_validate(handwriting_style)
        if isinstance(handwriting_style, dict)
        else handwriting_style
    )
    theme_enum = ThemeName(theme.lower()) if theme else nb.theme

    bundle = render_notebook(
        nb,
        theme=theme_enum,
        page_layout=layout,
        content_density=nb.content_density,
        handwriting_style=parsed_hw,
        embed_html_assets=False,
    )
    return {
        "notebook": bundle.notebook.model_dump(mode="json"),
        "pages": bundle.metadata.get("pages", []),
        "html": bundle.paged_html,
        "metadata": bundle.metadata,
    }
