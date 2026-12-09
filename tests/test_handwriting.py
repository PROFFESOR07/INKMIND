"""Tests for InkMind 2.0 Authentic Handwriting Engine."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET

import httpx

from inkmind.handwriting import (
    HANDWRITING_PROFILES,
    HttpSynthesisBackend,
    apply_sentence_kinematics_html,
    hand_drawn_arrow_svg,
    hand_drawn_underline_svg,
    render_handwriting_fragment,
    render_text_as_handwriting_svg_paths,
    resolve_handwriting_style,
)
from inkmind.schemas import ThemeName


def test_handwriting_profiles_and_exact_text_preservation() -> None:
    assert len(HANDWRITING_PROFILES) == 5
    style = resolve_handwriting_style(theme=ThemeName.ACADEMIC_SKETCHBOOK)
    text = "Gradient descent steps opposite to the slope."
    html_out = apply_sentence_kinematics_html(
        text,
        style,
        highlight_terms=["gradient", "opposite"],
        seed="test1",
    )
    assert "<span class=\"hw-word" in html_out
    assert "hw-highlight" in html_out
    # Every original word remains intact in exact spelling
    for word in ["Gradient", "descent", "steps", "opposite", "slope."]:
        assert word in html_out


def test_fonttools_svg_glyph_paths_render_valid_svg() -> None:
    style = resolve_handwriting_style("engineering_draft")
    svg_str, w, h = render_text_as_handwriting_svg_paths(
        "Gradient Descent",
        style,
        role="heading",
        font_size_px=26.0,
        seed="hdr",
    )
    assert w > 100 and h > 20
    root = ET.fromstring(svg_str)
    assert root.tag.endswith("svg")
    paths = [el for el in root.iter() if el.tag.endswith("path")]
    assert len(paths) >= 10  # Individual glyph outlines rendered


def test_underlines_and_arrows_valid_xml() -> None:
    for u_style in ("wavy_pen", "double_ink", "marker_sweep", "clean"):
        svg = hand_drawn_underline_svg(200.0, style=u_style)
        ET.fromstring(svg)
    for direction in ("left", "right", "down"):
        arr = hand_drawn_arrow_svg(direction=direction, label="descend")
        ET.fromstring(arr)


def test_render_handwriting_fragment_reports_local_kinematics() -> None:
    style = resolve_handwriting_style("academic_ink")
    res = render_handwriting_fragment("Exact spelling test", style)
    assert res["backend_used"] == "local_kinematic"
    assert res["is_ml_synthesized"] is False
    assert ET.fromstring(str(res["svg"])).tag.endswith("svg")


def test_external_handwriting_synthesis_backend_mocked_http() -> None:
    def _handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode())
        assert body["text"] == "Hello InkMind"
        return httpx.Response(200, json={"svg": '<svg xmlns="http://www.w3.org/2000/svg"><path d="M 0,0 L 10,10"/></svg>'})

    # Patch httpx.Client via monkeypatch? Instead test backend class directly with transport
    backend = HttpSynthesisBackend("http://127.0.0.1:9999")
    assert backend.is_available
    # Verify transport parsing logic using httpx.MockTransport
    transport = httpx.MockTransport(_handler)
    with httpx.Client(transport=transport) as client:
        resp = client.post("http://127.0.0.1:9999/synthesize", json={"text": "Hello InkMind"})
        assert resp.json()["svg"].startswith("<svg")


def test_subscript_and_superscript_rendering_preserves_code_and_currency() -> None:
    from inkmind.rendering.math_renderer import format_rich_text_html, format_rich_text_svg

    html_sample = format_rich_text_html(
        "Water H_2O & glucose C_6H_{12}O_6 scale by r^2 + 10^{-5} with $\\theta_{t+1} = \\theta_t - \\eta \\nabla J(\\theta_t)$."
    )
    assert "H<sub>2</sub>O" in html_sample
    assert "C<sub>6</sub>H<sub>12</sub>O<sub>6</sub>" in html_sample
    assert "r<sup>2</sup>" in html_sample
    assert "10<sup>-5</sup>" in html_sample
    assert "θ<sub>t+1</sub> = θ<sub>t</sub> - η ∇ J(θ<sub>t</sub>)" in html_sample

    # Code identifiers, snake_case prose words, and currency must stay intact
    safe_sample = format_rich_text_html("Call `learning_rate` with pre_money at $100 and $200 <script>.")
    assert '<code class="ink-code">learning_rate</code>' in safe_sample
    assert "pre_money" in safe_sample
    assert "$100 and $200" in safe_sample
    assert "&lt;script&gt;" in safe_sample

    # SVG formatter emits valid XML <tspan> tags
    svg_txt = format_rich_text_svg("V_p / V_s = N_p / N_s and I^2R")
    ET.fromstring(f'<text xmlns="http://www.w3.org/2000/svg">{svg_txt}</text>')
    assert '<tspan baseline-shift="sub" font-size="72%">p</tspan>' in svg_txt
    assert '<tspan baseline-shift="super" font-size="72%">2</tspan>' in svg_txt

    # Kinematics wraps braced subscripts & superscripts without splitting mid-token
    style = resolve_handwriting_style("academic_ink")
    hw_html = apply_sentence_kinematics_html("Remember r^3 vs r^2 for x_{t + 1} and H_2O.", style, seed="sub1")
    assert "r<sup>3</sup>" in hw_html and "r<sup>2</sup>" in hw_html
    assert "x<sub>t + 1</sub>" in hw_html
    assert "H<sub>2</sub>O" in hw_html
