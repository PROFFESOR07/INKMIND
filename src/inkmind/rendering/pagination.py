"""Pagination bridge delegating to the InkMind 2.0 paper composition engine."""

from __future__ import annotations

from inkmind.rendering.paper_composer import (
    MM_TO_PX,
    PageBlock,
    RenderedPage,
    compose_notebook_pages,
)
from inkmind.schemas.notebook import Notebook


def paginate_notebook(notebook: Notebook, *, embed_image_base64: bool = False) -> list[RenderedPage]:
    """Pack notebook content onto physical pages using `compose_notebook_pages`."""
    return compose_notebook_pages(notebook, embed_image_base64=embed_image_base64)


__all__ = ["MM_TO_PX", "PageBlock", "RenderedPage", "compose_notebook_pages", "paginate_notebook"]
