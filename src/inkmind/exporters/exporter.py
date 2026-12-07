"""Multi-format exporter producing PDF, PNG, SVG, HTML, and Markdown artifacts."""

from __future__ import annotations

import logging
import shutil
from collections.abc import Iterable
from pathlib import Path

from inkmind.config import InkMindSettings, validate_path_within_roots
from inkmind.exceptions import ExportError
from inkmind.rendering.engine import RenderedNotebookBundle, render_notebook
from inkmind.rendering.pdf_renderer import render_pdf
from inkmind.rendering.png_renderer import render_png_pages
from inkmind.rendering.svg_renderer import render_svg_pages
from inkmind.schemas.notebook import Notebook

logger = logging.getLogger("inkmind.exporters")

SUPPORTED_FORMATS = {"pdf", "png", "svg", "html", "markdown", "md"}


def _slugify(name: str) -> str:
    slug = "".join(c.lower() if c.isalnum() else "_" for c in name)
    return "_".join(p for p in slug.split("_") if p) or "inkmind_notebook"


def export_notebook(
    bundle_or_notebook: RenderedNotebookBundle | Notebook,
    *,
    formats: Iterable[str] = ("pdf", "png", "svg", "html", "markdown"),
    output_dir: str | Path,
    base_name: str | None = None,
    dpi: int | None = None,
    allowed_roots: Iterable[Path] | None = None,
    settings: InkMindSettings | None = None,
) -> dict[str, Path | list[Path]]:
    """Export a rendered notebook to the requested formats inside a sandboxed directory."""
    cfg = settings or InkMindSettings()
    bundle = (
        bundle_or_notebook
        if isinstance(bundle_or_notebook, RenderedNotebookBundle)
        else render_notebook(bundle_or_notebook)
    )

    roots = list(allowed_roots) if allowed_roots is not None else cfg.allowed_write_roots()
    safe_out_dir = validate_path_within_roots(output_dir, roots, must_exist=False)
    safe_out_dir.mkdir(parents=True, exist_ok=True)

    stem = _slugify(base_name or bundle.notebook.title)
    requested = [f.strip().lower() for f in formats if f and f.strip()]
    if not requested:
        raise ExportError("At least one export format must be specified.")

    unknown = [f for f in requested if f not in SUPPORTED_FORMATS]
    if unknown:
        raise ExportError(
            f"Unsupported export format(s): {', '.join(unknown)}. "
            "Supported formats: pdf, png, svg, html, markdown."
        )

    results: dict[str, Path | list[Path]] = {}
    dom_overflow_pages: list[int] = []

    # Export individual SVG diagrams alongside Markdown/HTML so markdown diagram links resolve cleanly
    if bundle.svg_assets:
        diag_dir = safe_out_dir / "diagrams"
        diag_dir.mkdir(parents=True, exist_ok=True)
        for diag_id, svg_str in bundle.svg_assets.items():
            (diag_dir / f"{diag_id}.svg").write_text(svg_str, encoding="utf-8")

    # Preserve original generated raster illustration assets alongside exports
    if bundle.raster_assets:
        assets_dir = safe_out_dir / "assets"
        assets_dir.mkdir(parents=True, exist_ok=True)
        for asset_path in bundle.raster_assets.values():
            if asset_path.exists():
                dest = assets_dir / asset_path.name
                if dest.resolve() != asset_path.resolve():
                    shutil.copy2(asset_path, dest)

    for fmt in requested:
        if fmt == "pdf":
            pdf_path = safe_out_dir / f"{stem}.pdf"
            written_pdf, dom_metrics = render_pdf(
                bundle.notebook,
                pdf_path,
                pages=bundle.pages,
                paged_html=bundle.paged_html,
            )
            results["pdf"] = written_pdf
            dom_overflow_pages = [
                int(m["page_number"]) for m in dom_metrics if m.get("overflow")
            ]
            if dom_overflow_pages:
                logger.warning("DOM overflow detected on PDF page(s): %s", dom_overflow_pages)

        elif fmt == "png":
            png_dir = safe_out_dir / "png"
            png_paths = render_png_pages(
                bundle.notebook,
                png_dir,
                pages=bundle.pages,
                paged_html=bundle.paged_html,
                dpi=dpi,
                filename_prefix=stem,
            )
            results["png"] = png_paths

        elif fmt == "svg":
            svg_dir = safe_out_dir / "svg"
            svg_paths = render_svg_pages(
                bundle.notebook,
                svg_dir,
                pages=bundle.pages,
                filename_prefix=stem,
            )
            results["svg"] = svg_paths

        elif fmt == "html":
            html_path = safe_out_dir / f"{stem}.html"
            html_path.write_text(bundle.interactive_html, encoding="utf-8")
            results["html"] = html_path

        elif fmt in {"markdown", "md"}:
            md_path = safe_out_dir / f"{stem}.md"
            md_path.write_text(bundle.markdown, encoding="utf-8")
            results["markdown"] = md_path

    if dom_overflow_pages:
        bundle.metadata["dom_overflow_pages"] = dom_overflow_pages

    return results
