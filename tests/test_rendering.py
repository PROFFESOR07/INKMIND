"""Tests for themes, pagination, HTML, SVG, and Markdown rendering."""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from inkmind.rendering import paginate_notebook, render_notebook, render_svg_pages
from inkmind.schemas import CustomThemeSpec, Notebook, PageLayout, PageSize, ThemeName

SAMPLE_JSON = Path(__file__).resolve().parents[1] / "examples" / "sample_notes.json"
_SCRIPT_STYLE_RE = re.compile(r"<(?:script|style)[^>]*>.*?</(?:script|style)>", re.IGNORECASE | re.DOTALL)


def _load_sample() -> Notebook:
    return Notebook.model_validate(json.loads(SAMPLE_JSON.read_text(encoding="utf-8")))


@pytest.mark.parametrize(
    "theme",
    [
        ThemeName.MINIMAL_NOTEBOOK,
        ThemeName.WHITEBOARD_CLASSROOM,
        ThemeName.ENGINEERING_NOTES,
        ThemeName.VISUAL_MIND_MAP,
        ThemeName.PERSONAL_STUDY_JOURNAL,
    ],
)
def test_render_all_builtin_themes(theme: ThemeName) -> None:
    nb = _load_sample()
    bundle = render_notebook(nb, theme=theme, embed_html_assets=False)
    assert len(bundle.pages) >= 1
    assert all(len(p.blocks) > 0 for p in bundle.pages)
    markup_only = _SCRIPT_STYLE_RE.sub("", bundle.interactive_html)
    assert "{{" not in markup_only
    assert "{%" not in markup_only
    assert bundle.notebook.title in bundle.interactive_html
    assert "$$" in bundle.markdown
    assert len(bundle.svg_assets) >= 1


def test_custom_theme_and_page_sizes(tmp_path: Path) -> None:
    nb = _load_sample()
    nb.theme = ThemeName.CUSTOM
    nb.custom_theme = CustomThemeSpec(
        background="#FFFFFF",
        paper_pattern="dot",
        primary_ink="#111111",
        accent_colors=["#0EA5E9", "#10B981"],
    )
    layout = PageLayout(page_size=PageSize.A4_LANDSCAPE)
    bundle = render_notebook(nb, page_layout=layout, embed_html_assets=False)
    assert bundle.metadata["width_mm"] == 297.0
    svg_paths = render_svg_pages(bundle.notebook, tmp_path, pages=bundle.pages)
    assert len(svg_paths) == len(bundle.pages)
    for sp in svg_paths:
        root = ET.fromstring(sp.read_text(encoding="utf-8"))
        assert root.tag.endswith("svg")


def test_pagination_telemetry() -> None:
    nb = _load_sample()
    pages = paginate_notebook(nb)
    assert pages
    for idx, p in enumerate(pages, start=1):
        assert p.page_number == idx
        assert p.total_pages == len(pages)
        assert p.fill_ratio <= 1.05
