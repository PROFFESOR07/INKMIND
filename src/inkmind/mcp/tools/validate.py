"""MCP tool implementation: validate_notebook."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from inkmind.config import InkMindSettings, validate_path_within_roots
from inkmind.intelligence.quality import validate_notebook
from inkmind.schemas.notebook import ExtractedDocument, Notebook


def run_validate_notebook(
    notebook: dict[str, Any],
    *,
    source_documents: list[dict[str, Any]] | None = None,
    rendered_pages: list[dict[str, Any]] | None = None,
    rendered_html: str | None = None,
    export_paths: dict[str, str | list[str]] | None = None,
    run_vision_review: bool = False,
    settings: InkMindSettings | None = None,
) -> dict[str, Any]:
    """Run educational, completeness, visual 2.0, and export integrity validation."""
    cfg = settings or InkMindSettings()
    nb = Notebook.model_validate(notebook)
    docs = [ExtractedDocument.model_validate(d) for d in source_documents] if source_documents else None

    safe_exports: dict[str, Path | list[Path]] | None = None
    if export_paths:
        roots = cfg.allowed_read_roots()
        safe_exports = {}
        for fmt, val in export_paths.items():
            if isinstance(val, list):
                safe_exports[fmt] = [validate_path_within_roots(p, roots) for p in val]
            else:
                safe_exports[fmt] = validate_path_within_roots(val, roots)

    report = validate_notebook(
        nb,
        source_documents=docs,
        rendered_pages=rendered_pages,
        rendered_html=rendered_html,
        export_paths=safe_exports,
        run_vision_review=run_vision_review,
        settings=cfg,
    )
    return report.model_dump(mode="json")
