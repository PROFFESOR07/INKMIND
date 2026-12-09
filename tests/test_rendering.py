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


def test_end_to_end_subscripts_superscripts_in_html_and_svg(tmp_path: Path) -> None:
    nb = Notebook.model_validate(
        {
            "id": "sub_sup_e2e",
            "title": "Aerobic Respiration H_2O & r^2",
            "subject": "Biology & Physics",
            "chapters": [
                {
                    "title": "Stoichiometry & Scaling",
                    "sections": [
                        {
                            "heading": "CO_2, O_2 & Area r^2",
                            "concepts": [
                                {
                                    "name": "Surface Scaling r^2 vs r^3",
                                    "definition": "Cells balance volume r^3 against surface area r^2 while oxidizing C_6H_{12}O_6 + O_2.",
                                    "explanation": "Update state x_{t+1} and track V_p / V_s alongside `learning_rate`.",
                                    "margin_note": "Watch r^3 vs r^2 and H_2O!",
                                    "formulas": [
                                        {
                                            "name": "Voltage Ratio V_p / V_s",
                                            "latex": "\\frac{V_p}{V_s} = \\frac{N_p}{N_s}",
                                            "plain_text": "V_p / V_s = N_p / N_s",
                                            "variables": {
                                                "V_p": "Primary EMF",
                                                "N_s": "Secondary turns",
                                            },
                                            "derivation_note": "Assumes zero I^2R copper loss.",
                                        }
                                    ],
                                    "key_takeaway": "Keep H_2O and CO_2 balanced; minimize I^2R.",
                                }
                            ],
                            "diagrams": [
                                {
                                    "id": "diag_sub",
                                    "title": "Flow of C_6H_{12}O_6 & O_2",
                                    "diagram_type": "flowchart",
                                    "concept": "Flow",
                                    "nodes": [
                                        {"id": "a", "label": "H_2O Input"},
                                        {"id": "b", "label": "CO_2 Output"},
                                    ],
                                    "edges": [{"source": "a", "target": "b", "label": "x^2"}],
                                }
                            ],
                            "comparison_tables": [
                                {
                                    "title": "Rates & r^2",
                                    "headers": ["Term", "Meaning"],
                                    "rows": [["x_i^2", "Squared term"]],
                                }
                            ],
                            "sticky_notes": ["Check x_{t+1} and O_2!"],
                        }
                    ],
                }
            ],
        }
    )
    bundle = render_notebook(nb, embed_html_assets=False)
    html_text = _SCRIPT_STYLE_RE.sub("", bundle.paged_html)
    assert "H<sub>2</sub>O" in html_text
    assert "C<sub>6</sub>H<sub>12</sub>O<sub>6</sub>" in html_text
    assert "r<sup>2</sup>" in html_text and "r<sup>3</sup>" in html_text
    assert "V<sub>p</sub>" in html_text and "N<sub>s</sub>" in html_text
    assert "x<sub>t+1</sub>" in html_text
    assert "I<sup>2</sup>R" in html_text
    assert '<code class="ink-code">learning_rate</code>' in html_text

    # SVG pages & diagrams must parse as valid XML and carry <tspan> scripts
    svg_paths = render_svg_pages(bundle.notebook, tmp_path, pages=bundle.pages)
    combined_svg = "\n".join(p.read_text(encoding="utf-8") for p in svg_paths)
    for p in svg_paths:
        ET.fromstring(p.read_text(encoding="utf-8"))
    assert '<tspan baseline-shift="sub"' in combined_svg
    assert '<tspan baseline-shift="super"' in combined_svg
