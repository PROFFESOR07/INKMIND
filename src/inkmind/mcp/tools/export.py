"""MCP tool implementation: export_notes."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from inkmind.config import InkMindSettings
from inkmind.exporters.exporter import export_notebook
from inkmind.rendering.engine import render_notebook
from inkmind.schemas.notebook import Notebook


def run_export_notes(
    rendered_or_notebook: dict[str, Any],
    *,
    formats: list[str] | None = None,
    output_dir: str | None = None,
    base_name: str | None = None,
    dpi: int | None = None,
    settings: InkMindSettings | None = None,
) -> dict[str, Any]:
    """Export a rendered or canonical notebook dict to PDF, PNG, SVG, HTML, and Markdown."""
    cfg = settings or InkMindSettings()
    nb_data = rendered_or_notebook.get("notebook", rendered_or_notebook)
    nb = Notebook.model_validate(nb_data)
    bundle = render_notebook(nb, embed_html_assets=True)

    target_dir = output_dir or str(cfg.output_dir)
    fmt_list = formats or ["pdf", "png", "svg", "html", "markdown"]

    exported = export_notebook(
        bundle,
        formats=fmt_list,
        output_dir=target_dir,
        base_name=base_name,
        dpi=dpi,
        settings=cfg,
    )

    serialized: dict[str, str | list[str]] = {}
    for fmt, val in exported.items():
        if isinstance(val, list):
            serialized[fmt] = [str(Path(p)) for p in val]
        else:
            serialized[fmt] = str(Path(val))

    return {
        "exports": serialized,
        "output_dir": str(Path(target_dir).resolve()),
        "metadata": bundle.metadata,
    }
