"""MCP tool implementation: preview_notebook."""

from __future__ import annotations

import base64
from pathlib import Path
from typing import Any

from inkmind.config import InkMindSettings, validate_path_within_roots
from inkmind.intelligence.quality import review_pages_with_vision
from inkmind.rendering.engine import render_notebook
from inkmind.rendering.png_renderer import render_png_pages
from inkmind.schemas.notebook import Notebook


def run_preview_notebook(
    notebook: dict[str, Any],
    *,
    output_dir: str | None = None,
    dpi: int = 120,
    run_vision_review: bool = False,
    return_base64: bool = False,
    settings: InkMindSettings | None = None,
) -> dict[str, Any]:
    """Generate PNG page previews for visual inspection and optional vision-model QA."""
    cfg = settings or InkMindSettings()
    nb = Notebook.model_validate(notebook)
    bundle = render_notebook(nb, embed_html_assets=False)

    preview_root = Path(output_dir) if output_dir else (cfg.output_dir / "previews" / (nb.id or "preview"))
    safe_dir = validate_path_within_roots(preview_root, cfg.allowed_write_roots(), must_exist=False)

    png_paths = render_png_pages(
        bundle.notebook,
        safe_dir,
        pages=bundle.pages,
        paged_html=bundle.paged_html,
        dpi=dpi,
        filename_prefix="preview",
    )

    vision_status = "not_requested"
    vision_notes: list[str] = []
    if run_vision_review:
        vision_status, vision_notes = review_pages_with_vision(png_paths, settings=cfg)

    result: dict[str, Any] = {
        "preview_pages": [str(p) for p in png_paths],
        "page_count": len(png_paths),
        "pages": bundle.metadata.get("pages", []),
        "vision_review_status": vision_status,
        "vision_review_notes": vision_notes,
    }
    if return_base64:
        result["preview_images_base64"] = [
            f"data:image/png;base64,{base64.b64encode(Path(p).read_bytes()).decode('ascii')}"
            for p in png_paths[:6]
        ]
    return result
