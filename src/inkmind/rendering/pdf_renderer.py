"""High-fidelity PDF renderer using Playwright Chromium."""

from __future__ import annotations

import logging
import tempfile
from pathlib import Path

from inkmind.exceptions import RenderError
from inkmind.rendering.html_renderer import render_html
from inkmind.rendering.pagination import RenderedPage, paginate_notebook
from inkmind.rendering.playwright_utils import (
    launch_chromium,
    run_sync_browser_task,
    wait_for_notebook_ready,
)
from inkmind.schemas.notebook import Notebook

logger = logging.getLogger("inkmind.rendering.pdf")


def render_pdf(
    notebook: Notebook,
    output_path: Path,
    *,
    pages: list[RenderedPage] | None = None,
    paged_html: str | None = None,
) -> tuple[Path, list[dict]]:
    """Render `notebook` to a printable multi-page PDF with embedded fonts and vector math."""
    resolved_pages = pages if pages is not None else paginate_notebook(notebook)
    html_content = paged_html or render_html(
        notebook,
        pages=resolved_pages,
        mode="paged",
        embed_assets=False,
    )

    output_path = output_path.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    layout = notebook.page_layout

    def _task(p) -> list[dict]:
        browser = launch_chromium(p)
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                html_file = Path(tmpdir) / "paged_notebook.html"
                html_file.write_text(html_content, encoding="utf-8")
                page = browser.new_page()
                page.goto(html_file.as_uri(), wait_until="load")
                dom_metrics = wait_for_notebook_ready(page)
                page.pdf(
                    path=str(output_path),
                    width=f"{layout.width_mm}mm",
                    height=f"{layout.height_mm}mm",
                    print_background=True,
                    margin={"top": "0mm", "right": "0mm", "bottom": "0mm", "left": "0mm"},
                    prefer_css_page_size=True,
                )
                return dom_metrics
        finally:
            browser.close()

    try:
        dom_metrics = run_sync_browser_task(_task)
    except RenderError:
        raise
    except Exception as exc:
        raise RenderError(f"Failed to render PDF to '{output_path}': {exc}") from exc

    if not output_path.exists() or output_path.stat().st_size == 0:
        raise RenderError(f"PDF export produced an empty or missing file at '{output_path}'.")

    return output_path, dom_metrics
