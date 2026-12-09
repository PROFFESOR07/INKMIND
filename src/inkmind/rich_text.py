"""Zero-dependency rich-text formatter for subscripts (`_`), superscripts (`^`), inline LaTeX, and Unicode math."""

from __future__ import annotations

import html
import re

_LATEX_SYMBOLS: dict[str, str] = {
    r"\nabla": "∇",
    r"\partial": "∂",
    r"\theta": "θ",
    r"\Theta": "Θ",
    r"\eta": "η",
    r"\alpha": "α",
    r"\beta": "β",
    r"\gamma": "γ",
    r"\Gamma": "Γ",
    r"\delta": "δ",
    r"\Delta": "Δ",
    r"\epsilon": "ε",
    r"\varepsilon": "ε",
    r"\lambda": "λ",
    r"\Lambda": "Λ",
    r"\mu": "μ",
    r"\nu": "ν",
    r"\rho": "ρ",
    r"\sigma": "σ",
    r"\Sigma": "Σ",
    r"\tau": "τ",
    r"\phi": "φ",
    r"\Phi": "Φ",
    r"\psi": "ψ",
    r"\Psi": "Ψ",
    r"\omega": "ω",
    r"\Omega": "Ω",
    r"\pi": "π",
    r"\Pi": "Π",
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
    r"\mp": "∓",
    r"\to": "→",
    r"\rightarrow": "→",
    r"\longrightarrow": "→",
    r"\leftarrow": "←",
    r"\Rightarrow": "⇒",
    r"\Leftrightarrow": "⇔",
    r"\in": "∈",
    r"\notin": "∉",
    r"\subset": "⊂",
    r"\subseteq": "⊆",
    r"\forall": "∀",
    r"\exists": "∃",
    r"\sqrt": "√",
    r"\propto": "∝",
    r"\equiv": "≡",
    r"\sim": "~",
}

_MATH_WORDS_FOR_SUB = {
    "theta",
    "alpha",
    "beta",
    "gamma",
    "delta",
    "epsilon",
    "eta",
    "lambda",
    "mu",
    "sigma",
    "phi",
    "psi",
    "omega",
    "rho",
    "tau",
    "nabla",
    "log",
    "ln",
    "sin",
    "cos",
    "tan",
    "exp",
    "arg",
    "max",
    "min",
    "loss",
    "grad",
    "net",
    "var",
    "cov",
    "std",
}

_GREEK_CHARS = frozenset("θΘαβγΓδΔεηλΛμνρσΣτφΦψΨωΩπΠ∇∂")
_SUBSCRIPT_MAP = str.maketrans("0123456789+-=()aeoxhklmnpstijruv", "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₒₓₕₖₗₘₙₚₛₜᵢⱼᵣᵤᵥ")
_SUPERSCRIPT_MAP = str.maketrans("0123456789+-=()ni", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ⁿⁱ")

_PROTECTED_SPAN_RE = re.compile(
    r"(https?://[^\s<>\"')]+)"
    r"|(`[^`\n]+`)"
    r"|(\\\([^\n]+?\\\))"
    r"|((?<!\\)\$(?!\s)([^$\n]{1,160}?)(?<!\s)\$(?!\d))"
)

_LATEX_CMD_RE = re.compile(r"\\[A-Za-z]+")
_CURRENCY_ONLY_RE = re.compile(r"^[\d,.\s]+(?:[MBKmkb]|million|billion|%)?$")


def _extract_braced(text: str, open_idx: int) -> tuple[str, int] | None:
    """Extract balanced `{...}` content starting at `open_idx`, returning `(inner, next_idx)`."""
    if open_idx >= len(text) or text[open_idx] != "{":
        return None
    depth = 0
    for i in range(open_idx, len(text)):
        ch = text[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[open_idx + 1 : i], i + 1
    return None


def _replace_tex_commands(text: str, *, allow_math_wrappers: bool = False) -> str:
    """Replace common TeX symbols (and optionally `\frac`, `\text{...}`) with clean Unicode."""
    out = text
    if allow_math_wrappers:
        frac_re = re.compile(r"\\frac\{([^{}]+)\}\{([^{}]+)\}")
        while frac_re.search(out):
            out = frac_re.sub(r"(\1)/(\2)", out)
        out = re.sub(r"\\(?:text|mathrm|mathbf|boldsymbol|mathit)\{([^{}]+)\}", r"\1", out)
        out = re.sub(r"\\[,;!]", " ", out)

    def _sub_cmd(match: re.Match[str]) -> str:
        cmd = match.group(0)
        return _LATEX_SYMBOLS.get(cmd, cmd)

    return _LATEX_CMD_RE.sub(_sub_cmd, out)


def _looks_like_inline_math(inner: str) -> bool:
    """Return True if `$inner$` is genuine math rather than prose between currency values."""
    if any(ch in inner for ch in ("_", "^", "\\", "=", "<", ">", "+", "*", "/")):
        return True
    if _CURRENCY_ONLY_RE.match(inner.strip()):
        return False
    if re.match(r"^\d", inner.strip()):
        return False
    return len(inner.split()) <= 3


def _format_plain_segment(
    segment: str,
    *,
    in_math: bool,
    target: str,  # "html" | "svg"
) -> str:
    """Convert subscripts (`_`) and superscripts (`^`) in a plain text segment safely."""
    out: list[str] = []
    n = len(segment)
    i = 0

    def _wrap_sub(content: str) -> str:
        rendered = _format_plain_segment(content, in_math=True, target=target)
        if target == "svg":
            return f'<tspan baseline-shift="sub" font-size="72%">{rendered}</tspan>'
        return f"<sub>{rendered}</sub>"

    def _wrap_sup(content: str) -> str:
        rendered = _format_plain_segment(content, in_math=True, target=target)
        if target == "svg":
            return f'<tspan baseline-shift="super" font-size="72%">{rendered}</tspan>'
        return f"<sup>{rendered}</sup>"

    def _valid_base_before(pos: int) -> str | None:
        if pos == 0:
            return None
        prev = segment[pos - 1]
        if prev in {")", "]"} or prev.isdigit():
            return prev
        if prev.isalpha() or prev in _GREEK_CHARS:
            j = pos - 1
            while j > 0 and (segment[j - 1].isalpha() or segment[j - 1] in _GREEK_CHARS):
                j -= 1
            if j > 0 and segment[j - 1] == "_":
                return None
            return segment[j:pos]
        return None

    def _allow_script_after(op_pos: int, base: str | None) -> bool:
        op = segment[op_pos]
        if base is None:
            return False
        if op == "^":
            return True
        if in_math or (op_pos + 1 < n and segment[op_pos + 1] == "{"):
            return True
        rest = segment[op_pos + 1 :]
        m_digits = re.match(r"^(\d+)(?=$|[^0-9_])", rest)
        if m_digits:
            next_idx = op_pos + 1 + len(m_digits.group(1))
            followed_by_elem = next_idx < n and segment[next_idx].isupper()
            return len(base) <= 3 or base.lower() in _MATH_WORDS_FOR_SUB or followed_by_elem
        m_short = re.match(r"^([A-Za-z0-9+\-]{1,4})(?=$|[^A-Za-z0-9_])", rest)
        if m_short:
            return len(base) == 1 or base.lower() in _MATH_WORDS_FOR_SUB
        return False

    while i < n:
        ch = segment[i]
        if ch in {"_", "^"} and i + 1 < n:
            base = _valid_base_before(i)
            if base is None and out and out[-1].startswith(("<sub>", "<sup>", "<tspan baseline-shift=")):
                base = "_prev_sub_"
            if base is not None and _allow_script_after(i, "x" if base == "_prev_sub_" else base):
                braced = _extract_braced(segment, i + 1)
                if braced is not None:
                    inner, next_i = braced
                    out.append(_wrap_sub(inner) if ch == "_" else _wrap_sup(inner))
                    i = next_i
                    continue

                rest = segment[i + 1 :]
                if ch == "^":
                    m_sup = re.match(r"^([+-]?\d+|[*T+\-]|[A-Za-z])(?=$|[^A-Za-z0-9]|(?<=\d)[A-Z^_])", rest)
                    if m_sup:
                        token = m_sup.group(1)
                        out.append(_wrap_sup(token))
                        i += 1 + len(token)
                        continue
                else:
                    m_sub = re.match(r"^(\d+)(?=$|[^0-9_])", rest) or re.match(
                        r"^([A-Za-z0-9+\-]{1,4})(?=$|[^A-Za-z0-9_])", rest
                    )
                    if m_sub:
                        token = m_sub.group(1)
                        out.append(_wrap_sub(token))
                        i += 1 + len(token)
                        continue

        out.append(html.escape(ch, quote=True))
        i += 1

    return "".join(out)


def _format_rich_text(text: str, *, target: str) -> str:
    if not text:
        return ""

    parts: list[str] = []
    pos = 0
    for m in _PROTECTED_SPAN_RE.finditer(text):
        if m.start() > pos:
            chunk = _replace_tex_commands(text[pos : m.start()], allow_math_wrappers=False)
            parts.append(_format_plain_segment(chunk, in_math=False, target=target))

        url_tok, code_tok, paren_math, dollar_full, dollar_inner = m.groups()
        if url_tok is not None:
            parts.append(html.escape(url_tok, quote=True))
        elif code_tok is not None:
            inner_code = html.escape(code_tok[1:-1], quote=True)
            if target == "html":
                parts.append(f'<code class="ink-code">{inner_code}</code>')
            else:
                parts.append(inner_code)
        elif paren_math is not None:
            math_body = _replace_tex_commands(paren_math[2:-2], allow_math_wrappers=True).strip()
            parts.append(_format_plain_segment(math_body, in_math=True, target=target))
        elif dollar_full is not None:
            if _looks_like_inline_math(dollar_inner):
                math_body = _replace_tex_commands(dollar_inner, allow_math_wrappers=True).strip()
                parts.append(_format_plain_segment(math_body, in_math=True, target=target))
            else:
                chunk = _replace_tex_commands(dollar_full, allow_math_wrappers=False)
                parts.append(_format_plain_segment(chunk, in_math=False, target=target))

        pos = m.end()

    if pos < len(text):
        tail = _replace_tex_commands(text[pos:], allow_math_wrappers=False)
        parts.append(_format_plain_segment(tail, in_math=False, target=target))

    return "".join(parts)


def format_rich_text_html(text: str) -> str:
    """Format chemical/math subscripts (`_`), superscripts (`^`), inline LaTeX, and code spans into HTML."""
    return _format_rich_text(str(text), target="html")


def format_rich_text_svg(text: str) -> str:
    """Format subscripts (`_`), superscripts (`^`), and inline TeX for SVG `<text>` bodies."""
    return _format_rich_text(str(text), target="svg")


def tokenize_rich_text_units(text: str) -> list[str]:
    """Split text on whitespace without breaking inside `` `...` ``, `$...$`, `\\(...\\)`, or `{...}`."""
    tokens: list[str] = []
    cur: list[str] = []
    n = len(text)
    i = 0
    brace_depth = 0
    in_code = False
    in_dollar = False
    in_paren_math = False

    while i < n:
        ch = text[i]
        if ch == "`" and not in_dollar and not in_paren_math:
            in_code = not in_code
            cur.append(ch)
            i += 1
            continue
        if not in_code:
            if text.startswith("\\(", i) and not in_dollar:
                in_paren_math = True
                cur.append("\\(")
                i += 2
                continue
            if text.startswith("\\)", i) and in_paren_math:
                in_paren_math = False
                cur.append("\\)")
                i += 2
                continue
            if ch == "$" and (i == 0 or text[i - 1] != "\\") and not in_paren_math:
                if not in_dollar:
                    close_idx = text.find("$", i + 1)
                    if close_idx != -1 and "\n" not in text[i:close_idx]:
                        inner_cand = text[i + 1 : close_idx]
                        if inner_cand and not inner_cand[0].isspace() and not inner_cand[-1].isspace() and _looks_like_inline_math(inner_cand):
                            in_dollar = True
                else:
                    in_dollar = False
                cur.append(ch)
                i += 1
                continue
            if ch == "{":
                brace_depth += 1
            elif ch == "}" and brace_depth > 0:
                brace_depth -= 1

        inside_protected = in_code or in_dollar or in_paren_math or brace_depth > 0
        if ch.isspace() and not inside_protected:
            if cur:
                tokens.append("".join(cur))
                cur.clear()
            tokens.append(" ")
        else:
            cur.append(ch)
        i += 1

    if cur:
        tokens.append("".join(cur))
    return tokens


def latex_to_unicode(latex: str) -> str:
    """Convert common LaTeX math expressions into clean, readable Unicode for SVG/plain fallback."""
    out = latex.strip()
    frac_re = re.compile(r"\\frac\{([^{}]+)\}\{([^{}]+)\}")
    while frac_re.search(out):
        out = frac_re.sub(r"(\1) / (\2)", out)

    out = re.sub(r"\\(?:text|mathrm|mathbf|boldsymbol)\{([^{}]+)\}", r"\1", out)

    for cmd in sorted(_LATEX_SYMBOLS.keys(), key=len, reverse=True):
        out = out.replace(cmd, _LATEX_SYMBOLS[cmd])

    out = re.sub(r"_\{([^{}]+)\}", lambda m: m.group(1).translate(_SUBSCRIPT_MAP), out)
    out = re.sub(r"_([A-Za-z0-9])", lambda m: m.group(1).translate(_SUBSCRIPT_MAP), out)
    out = re.sub(r"\^\{([^{}]+)\}", lambda m: m.group(1).translate(_SUPERSCRIPT_MAP), out)
    out = re.sub(r"\^([A-Za-z0-9])", lambda m: m.group(1).translate(_SUPERSCRIPT_MAP), out)

    out = out.replace("{", "").replace("}", "")
    out = re.sub(r"\\[,;!]", " ", out)
    out = re.sub(r"\s+", " ", out).strip()
    return out
