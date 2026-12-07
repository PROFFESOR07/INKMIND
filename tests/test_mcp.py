"""Tests for InkMind 2.0 MCP server registration (14 tools), tool execution, and sandboxing."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from inkmind.config import InkMindSettings
from inkmind.exceptions import PathSecurityError
from inkmind.mcp.server import create_mcp_server


def _extract_payload(result):
    """Normalize MCP tool return payloads across mcp v1 & v2 result shapes."""
    if isinstance(result, dict):
        return result
    if isinstance(result, tuple) and len(result) == 2 and isinstance(result[1], dict):
        return result[1]
    if isinstance(result, list) and result:
        first = result[0]
        if hasattr(first, "text"):
            return json.loads(first.text)
    if hasattr(result, "structuredContent") and result.structuredContent:
        return result.structuredContent
    if hasattr(result, "content") and result.content:
        first = result.content[0]
        if hasattr(first, "text"):
            return json.loads(first.text)
    raise AssertionError(f"Unexpected MCP call_tool result: {type(result)} -> {result!r}")


@pytest.mark.asyncio
async def test_mcp_server_registers_all_fifteen_tools(tmp_path: Path) -> None:
    settings = InkMindSettings(workspace_roots=[tmp_path], output_dir=tmp_path / "out")
    server = create_mcp_server(settings)

    tools = await server.list_tools()
    names = {t.name for t in tools}
    expected = {
        "extract_document",
        "analyse_content",
        "generate_notes",
        "create_visual_plan",
        "generate_illustration",
        "attach_illustration",
        "generate_diagram",
        "render_handwriting",
        "compose_page",
        "render_notes",
        "preview_notebook",
        "update_notebook_style",
        "export_notes",
        "create_notebook",
        "validate_notebook",
        "parse_skill_command",
    }
    assert expected.issubset(names)


@pytest.mark.asyncio
async def test_mcp_v2_tools_end_to_end_and_sandboxing(tmp_path: Path) -> None:
    workspace = tmp_path / "ws"
    out_dir = tmp_path / "out"
    workspace.mkdir()
    out_dir.mkdir()

    src_md = workspace / "lesson.md"
    src_md.write_text(
        "# Gradient Descent\n\nGradient Descent is defined as iterative optimization opposite the gradient.\n\n"
        "$$\\theta_{t+1} = \\theta_t - \\eta \\nabla J(\\theta_t)$$\n",
        encoding="utf-8",
    )

    settings = InkMindSettings(workspace_roots=[workspace], output_dir=out_dir)
    server = create_mcp_server(settings)

    # 1. render_handwriting
    hw_res = _extract_payload(
        await server.call_tool("render_handwriting", {"text": "Follow the negative slope", "role": "heading"})
    )
    assert hw_res["svg"].startswith("<svg")
    assert hw_res["backend_used"] == "local_kinematic"

    # 2. generate_illustration (honestly reports unconfigured provider & compiled host prompt without faking)
    ill_res = _extract_payload(
        await server.call_tool(
            "generate_illustration",
            {"subject": "Ball rolling down a curved valley", "labels": ["Loss", "Minimum"]},
        )
    )
    assert ill_res["status"] == "pending_no_provider"
    assert ill_res["file_path"] is None
    assert "host_llm_instructions" in ill_res and ill_res["compiled_prompt"]

    # 2b. Host-LLM delegation via attach_illustration (no API key needed)
    import base64
    import io

    from PIL import Image, ImageDraw

    buf = io.BytesIO()
    im = Image.new("RGB", (400, 300), (245, 240, 232))
    ImageDraw.Draw(im).line([(40, 220), (200, 80), (360, 200)], fill=(30, 64, 175), width=5)
    im.save(buf, format="PNG")
    b64_payload = f"data:image/png;base64,{base64.b64encode(buf.getvalue()).decode('ascii')}"
    att_res = _extract_payload(
        await server.call_tool(
            "attach_illustration",
            {
                "concept_name": "Loss Valley",
                "image_base64": b64_payload,
                "labels": ["Loss", "Minimum"],
            },
        )
    )
    assert att_res["status"] == "generated"
    assert Path(att_res["pregenerated_asset_path"]).exists()
    assert att_res["visual_plan_snippet"]["pregenerated_asset_path"] == att_res["pregenerated_asset_path"]

    # 3. create_notebook with default compact density & academic_sketchbook
    nb_res = _extract_payload(
        await server.call_tool(
            "create_notebook",
            {
                "sources": [str(src_md)],
                "export_formats": ["pdf", "html", "markdown", "svg", "png"],
                "theme": "academic_sketchbook",
                "content_density": "compact",
                "output_dir": str(out_dir / "gd_compact"),
            },
        )
    )
    assert nb_res["quality_report"]["passed"] is True
    assert nb_res["processing_summary"]["content_density"] == "compact"
    assert Path(nb_res["exports"]["pdf"]).exists()

    # 4. create_visual_plan + update_notebook_style + compose_page + preview_notebook
    vp_res = _extract_payload(await server.call_tool("create_visual_plan", {"notebook": nb_res["notebook"]}))
    assert "counts" in vp_res

    sty_res = _extract_payload(
        await server.call_tool(
            "update_notebook_style",
            {
                "notebook": vp_res["notebook"],
                "theme": "illustrated_science_notebook",
                "content_density": "descriptive",
                "orientation": "landscape",
            },
        )
    )
    assert sty_res["applied_style"]["content_density"] == "descriptive"
    assert sty_res["applied_style"]["orientation"] == "landscape"

    comp_res = _extract_payload(await server.call_tool("compose_page", {"notebook": sty_res["notebook"]}))
    assert comp_res["metadata"]["orientation"] == "landscape"

    cmd_res = _extract_payload(
        await server.call_tool(
            "parse_skill_command",
            {"raw_command": "/inkmind illustrated flow battle of panipat"},
        )
    )
    assert cmd_res["include_optional_illustrations"] is True
    assert cmd_res["page_flow"] == "continuous"
    assert cmd_res["topic_or_inputs"] == ["battle of panipat"]

    prev_res = _extract_payload(
        await server.call_tool(
            "preview_notebook",
            {
                "notebook": sty_res["notebook"],
                "output_dir": str(out_dir / "previews"),
                "run_vision_review": True,
                "return_base64": True,
            },
        )
    )
    assert prev_res["page_count"] >= 1
    assert Path(prev_res["preview_pages"][0]).exists()
    assert prev_res["vision_review_status"] == "skipped_no_vision_provider"
    assert prev_res["preview_images_base64"][0].startswith("data:image/png;base64,")

    # 5. Path sandboxing check outside workspace
    outside_file = tmp_path / "outside.txt"
    outside_file.write_text("forbidden", encoding="utf-8")
    with pytest.raises((PathSecurityError, Exception)):
        await server.call_tool("extract_document", {"source": str(outside_file)})


def test_settings_parses_comma_separated_workspace_roots(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    dir_a = tmp_path / "a"
    dir_b = tmp_path / "b"
    dir_a.mkdir()
    dir_b.mkdir()
    monkeypatch.setenv("INKMIND_WORKSPACE_ROOTS", f"{dir_a},{dir_b}")
    monkeypatch.setenv("INKMIND_OUTPUT_DIR", str(tmp_path / "out"))

    cfg = InkMindSettings()
    assert cfg.workspace_roots == [dir_a.resolve(), dir_b.resolve()]
    assert cfg.output_dir == (tmp_path / "out").resolve()


def test_remote_transport_security_configuration() -> None:
    from inkmind.mcp.server import build_transport_security

    sec_hosts = build_transport_security(host="127.0.0.1", port=8000, allowed_hosts=["demo.ngrok-free.app"])
    assert sec_hosts is not None
    assert sec_hosts.enable_dns_rebinding_protection is True
    assert "demo.ngrok-free.app" in sec_hosts.allowed_hosts

    sec_open = build_transport_security(host="127.0.0.1", port=8000, allow_remote_hosts=True)
    assert sec_open is not None
    assert sec_open.enable_dns_rebinding_protection is False

