"""High-resolution per-page PNG renderer using Playwright Chromium + Pillow DPI tagging."""

from __future__ import annotations

import math
import tempfile
from pathlib import Path

from PIL import Image

from inkmind.exceptions import RenderError
from inkmind.rendering.html_renderer import render_html
from inkmind.rendering.pagination import MM_TO_PX, RenderedPage, paginate_notebook
from inkmind.rendering.playwright_utils import (
    launch_chromium,
    run_sync_browser_task,
    wait_for_notebook_ready,
)
from inkmind.schemas.notebook import Notebook


def render_png_pages(
    notebook: Notebook,
    output_dir: Path,
    *,
    pages: list[RenderedPage] | None = None,
    paged_html: str | None = None,
    dpi: int | None = None,
    filename_prefix: str = "page",
) -> list[Path]:
    """Render each paginated notebook page to an individual high-DPI PNG file."""
    resolved_pages = pages if pages is not None else paginate_notebook(notebook)
    html_content = paged_html or render_html(
        notebook,
        pages=resolved_pages,
        mode="paged",
        embed_assets=False,
    )

    layout = notebook.page_layout
    target_dpi = dpi or layout.dpi
    scale = max(1.0, min(4.0, target_dpi / 96.0))
    vp_w = max(800, int(math.ceil(layout.width_mm * MM_TO_PX)) + 48)
    vp_h = max(900, int(math.ceil(layout.height_mm * MM_TO_PX)) + 48)

    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    generated_paths: list[Path] = []

    def _task(p) -> list[Path]:
        browser = launch_chromium(p)
        paths: list[Path] = []
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                html_file = Path(tmpdir) / "paged_notebook.html"
                html_file.write_text(html_content, encoding="utf-8")
                context = browser.new_context(
                    viewport={"width": vp_w, "height": vp_h},
                    device_scale_factor=scale,
                )
                page = context.new_page()
                page.goto(html_file.as_uri(), wait_until="load")
                wait_for_notebook_ready(page)

                locators = page.locator(".notebook-page")
                count = locators.count()
                if count == 0:
                    raise RenderError("No .notebook-page elements found for PNG rendering.")

                for idx in range(count):
                    out_file = output_dir / f"{filename_prefix}_{idx + 1:03d}.png"
                    locators.nth(idx).screenshot(path=str(out_file), type="png")
                    # Stamp exact DPI metadata cleanly
                    with Image.open(out_file) as im:
                        im.save(out_file, format="PNG", dpi=(target_dpi, target_dpi))
                    paths.append(out_file)
                return paths
        finally:
            browser.close()

    try:
        generated_paths = run_sync_browser_task(_task)
    except RenderError:
        raise
    except Exception as exc:
        raise RenderError(f"Failed to render PNG pages in '{output_dir}': {exc}") from exc

    return generated_paths
