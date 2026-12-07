"""MCP tool implementation: update_notebook_style."""

from __future__ import annotations

from typing import Any

from inkmind.handwriting.profiles import resolve_handwriting_style
from inkmind.schemas.notebook import (
    CustomThemeSpec,
    Notebook,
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


def run_update_notebook_style(
    notebook: dict[str, Any],
    *,
    theme: str | None = None,
    content_density: str | None = None,
    handwriting_style: dict[str, Any] | str | None = None,
    page_size: str | None = None,
    orientation: str | None = None,
    page_flow: str | None = None,
    minimize_blank_space: bool | None = None,
    custom_theme: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Update visual theme, density, handwriting, and orientation without regenerating educational content."""
    nb = Notebook.model_validate(notebook)
    if theme:
        nb.theme = ThemeName(theme.lower())
    if custom_theme is not None:
        nb.custom_theme = CustomThemeSpec.model_validate(custom_theme)
    if content_density:
        nb.content_density = ContentDensity(content_density.lower())

    if handwriting_style is not None:
        parsed_hw: HandwritingStyle | str = (
            HandwritingStyle.model_validate(handwriting_style)
            if isinstance(handwriting_style, dict)
            else handwriting_style
        )
        nb.handwriting_style = resolve_handwriting_style(parsed_hw, theme=nb.theme)
    elif theme:
        nb.handwriting_style = resolve_handwriting_style(theme=nb.theme)

    ps = PageSize(page_size) if page_size else nb.page_layout.page_size
    orient = PageOrientation(orientation.lower()) if orientation else nb.page_layout.orientation
    flow = PageFlowMode(page_flow.lower()) if page_flow else nb.page_layout.page_flow
    min_blank = nb.page_layout.minimize_blank_space if minimize_blank_space is None else bool(minimize_blank_space)
    nb.page_layout = PageLayout.model_validate(
        {
            "page_size": ps.value,
            "orientation": orient.value,
            "content_density": nb.content_density.value,
            "page_flow": flow.value,
            "minimize_blank_space": min_blank,
            "dpi": nb.page_layout.dpi,
            "show_page_numbers": nb.page_layout.show_page_numbers,
            "show_source_references": nb.page_layout.show_source_references,
            "show_margin_notes": nb.page_layout.show_margin_notes,
        }
    )
    return {
        "notebook": nb.model_dump(mode="json"),
        "applied_style": {
            "theme": nb.theme.value,
            "content_density": nb.content_density.value,
            "handwriting_profile": nb.handwriting_style.profile if nb.handwriting_style else "default",
            "page_size": nb.page_layout.page_size.value,
            "orientation": nb.page_layout.orientation.value,
            "page_flow": nb.page_layout.page_flow.value,
            "minimize_blank_space": nb.page_layout.minimize_blank_space,
        },
    }
