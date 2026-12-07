"""Mathematical expression helpers: LaTeX-to-Unicode converter and KaTeX asset loader."""

from __future__ import annotations

import base64
import re
from pathlib import Path

ASSETS_DIR = Path(__file__).resolve().parent / "assets" / "katex"

_LATEX_SYMBOLS: dict[str, str] = {
    r"\nabla": "∇",
    r"\partial": "∂",
    r"\theta": "θ",
    r"\Theta": "Θ",
    r"\eta": "η",
    r"\alpha": "α",
    r"\beta": "β",
    r"\gamma": "γ",
    r"\delta": "δ",
    r"\Delta": "Δ",
    r"\epsilon": "ε",
    r"\varepsilon": "ε",
    r"\lambda": "λ",
    r"\mu": "μ",
    r"\sigma": "σ",
    r"\Sigma": "Σ",
    r"\phi": "φ",
    r"\Phi": "Φ",
    r"\omega": "ω",
    r"\Omega": "Ω",
    r"\pi": "π",
    r"\sum": "∑",
    r"\prod": "∏",
    r"\int": "∫",
    r"\infty": "∞",
    r"\approx": "≈",
    r"\neq": "≠",
    r"\le": "≤",
    r"\leq": "≤",
    r"\ge": "≥",
    r"\geq": "≥",
    r"\times": "×",
    r"\cdot": "·",
    r"\pm": "±",
    r"\to": "→",
    r"\rightarrow": "→",
    r"\leftarrow": "←",
    r"\Rightarrow": "⇒",
    r"\in": "∈",
    r"\forall": "∀",
    r"\exists": "∃",
    r"\sqrt": "√",
    r"\hat": "^",
}

_SUBSCRIPT_MAP = str.maketrans("0123456789+-=()aeoxhklmnpstijruv", "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₒₓₕₖₗₘₙₚₛₜᵢⱼᵣᵤᵥ")
_SUPERSCRIPT_MAP = str.maketrans("0123456789+-=()ni", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿⁱ")


def latex_to_unicode(latex: str) -> str:
    """Convert common LaTeX math expressions into clean, readable Unicode for SVG/plain fallback."""
    out = latex.strip()
    # Convert \frac{a}{b} -> (a) / (b)
    frac_re = re.compile(r"\\frac\{([^{}]+)\}\{([^{}]+)\}")
    while frac_re.search(out):
        out = frac_re.sub(r"(\1) / (\2)", out)

    # Convert \text{...} / \mathrm{...} / \mathbf{...}
    out = re.sub(r"\\(?:text|mathrm|mathbf|boldsymbol)\{([^{}]+)\}", r"\1", out)

    # Replace longer commands first
    for cmd in sorted(_LATEX_SYMBOLS.keys(), key=len, reverse=True):
        out = out.replace(cmd, _LATEX_SYMBOLS[cmd])

    # Subscripts _{...} or _x
    out = re.sub(r"_\{([^{}]+)\}", lambda m: m.group(1).translate(_SUBSCRIPT_MAP), out)
    out = re.sub(r"_([A-Za-z0-9])", lambda m: m.group(1).translate(_SUBSCRIPT_MAP), out)

    # Superscripts ^{...} or ^x
    out = re.sub(r"\^\{([^{}]+)\}", lambda m: m.group(1).translate(_SUPERSCRIPT_MAP), out)
    out = re.sub(r"\^([A-Za-z0-9])", lambda m: m.group(1).translate(_SUPERSCRIPT_MAP), out)

    out = out.replace("{", "").replace("}", "")
    out = re.sub(r"\\[,;!]", " ", out)
    out = re.sub(r"\s+", " ", out).strip()
    return out


def load_katex_inline_assets() -> tuple[str, str]:
    """Return `(katex_css_with_embedded_fonts, katex_js)` for offline self-contained HTML.

    Falls back to empty strings if the local KaTeX bundle is absent.
    """
    css_file = ASSETS_DIR / "katex.min.css"
    js_file = ASSETS_DIR / "katex.min.js"
    if not css_file.exists() or not js_file.exists():
        return "", ""

    css = css_file.read_text(encoding="utf-8")
    fonts_dir = ASSETS_DIR / "fonts"

    def _embed_font(match: re.Match[str]) -> str:
        rel = match.group(1)
        fpath = fonts_dir / Path(rel).name
        if not fpath.exists():
            return match.group(0)
        b64 = base64.b64encode(fpath.read_bytes()).decode("ascii")
        return f"url(data:font/woff2;base64,{b64})"

    inlined_css = re.sub(r"url\((fonts/[^)]+\.woff2)\)", _embed_font, css)
    js = js_file.read_text(encoding="utf-8")
    return inlined_css, js
