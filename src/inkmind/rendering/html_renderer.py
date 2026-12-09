"""HTML renderer using Jinja2 templates, paper-composer spreads, bundled fonts, and offline KaTeX."""

from __future__ import annotations

from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

from inkmind.exceptions import RenderError
from inkmind.handwriting.profiles import resolve_handwriting_style
from inkmind.rendering.math_renderer import format_rich_text_html, load_katex_inline_assets
from inkmind.rendering.pagination import RenderedPage, paginate_notebook
from inkmind.rendering.themes import build_font_face_css, resolve_theme
from inkmind.schemas.notebook import Notebook
from inkmind.schemas.visual import ContentDensity

RENDERING_DIR = Path(__file__).resolve().parent
STYLES_DIR = RENDERING_DIR / "styles"


def _jinja_env() -> Environment:
    env = Environment(
        loader=FileSystemLoader(str(RENDERING_DIR)),
        autoescape=select_autoescape(["html", "xml"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.filters["inkmind_rich"] = lambda val: Markup(format_rich_text_html("" if val is None else str(val)))
    return env


def render_html(
    notebook: Notebook,
    *,
    pages: list[RenderedPage] | None = None,
    mode: str = "interactive",
    embed_assets: bool = True,
) -> str:
    """Render a `Notebook` to either `interactive` (TOC + search) or `paged` HTML."""
    if mode not in {"interactive", "paged"}:
        raise RenderError(f"Unsupported HTML render mode '{mode}'. Use 'interactive' or 'paged'.")

    resolved_pages = (
        pages
        if pages is not None
        else paginate_notebook(notebook, embed_image_base64=embed_assets)
    )
    hw = notebook.handwriting_style or resolve_handwriting_style(theme=notebook.theme)
    theme = resolve_theme(notebook.theme, notebook.custom_theme, handwriting_style=hw)
    layout = notebook.page_layout
    density = (notebook.content_density or layout.content_density or ContentDensity.COMPACT).value

    env = _jinja_env()
    base_css_tpl = env.from_string((STYLES_DIR / "base.css").read_text(encoding="utf-8"))
    base_css = base_css_tpl.render(theme=theme, layout=layout, hw=hw)

    font_face_css = build_font_face_css(theme, embed_base64=embed_assets, handwriting_style=hw)
    katex_css, katex_js = load_katex_inline_assets()

    template_name = (
        "templates/notebook_interactive.html.j2"
        if mode == "interactive"
        else "templates/notebook_paged.html.j2"
    )
    template = env.get_template(template_name)
    return template.render(
        notebook=notebook,
        pages=resolved_pages,
        theme=theme,
        layout=layout,
        hw=hw,
        density=density,
        base_css=base_css,
        font_face_css=font_face_css,
        katex_css=katex_css,
        katex_js=katex_js,
    )
