"""InkMind 2.0 MCP Server exposing all 16 educational, visual-intelligence, handwriting, and export tools."""

from __future__ import annotations

import argparse
from typing import Any, Literal

from mcp.types import ToolAnnotations

try:
    from mcp.server.mcpserver import MCPServer as FastMCP
except ImportError:  # pragma: no cover - mcp < 2.0 compatibility
    from mcp.server.fastmcp import FastMCP  # type: ignore[attr-defined,no-redef]

from mcp.server.transport_security import TransportSecuritySettings

from inkmind.config import InkMindSettings, configure_logging
from inkmind.mcp.tools import (
    run_analyse_content,
    run_attach_illustration,
    run_compose_page,
    run_create_notebook,
    run_create_visual_plan,
    run_export_notes,
    run_extract_document,
    run_generate_diagram,
    run_generate_illustration,
    run_generate_notes,
    run_parse_skill_command,
    run_preview_notebook,
    run_render_handwriting,
    run_render_notes,
    run_update_notebook_style,
    run_validate_notebook,
)


def create_mcp_server(settings: InkMindSettings | None = None) -> FastMCP:
    """Create and configure the InkMind 2.0 MCP server with all 16 tools."""
    cfg = settings or InkMindSettings()
    configure_logging(cfg.log_level)

    read_only = ToolAnnotations(read_only_hint=True, destructive_hint=False, open_world_hint=False)
    write_local = ToolAnnotations(read_only_hint=False, destructive_hint=False, open_world_hint=False)

    mcp = FastMCP(
        name="inkmind",
        instructions=(
            "InkMind 2.0 transforms educational sources or topics into illustrated, "
            "handwritten-style learning notebooks with visual planning, AI raster illustration "
            "integration, handwriting kinematics, paper-savvy compact/descriptive composition, "
            "and PDF/PNG/SVG/HTML/Markdown export. "
            "When no server image API key is configured (INKMIND_IMAGE_PROVIDER=none or host_llm), "
            "generate unlabelled educational illustrations using YOUR OWN native image capability "
            "from `compiled_prompt` and pass them via `attach_illustration` or "
            "`visual_plan.pregenerated_image_base64` / `pregenerated_asset_path`. "
            "All file operations stay within configured workspace and output roots."
        ),
    )

    @mcp.tool(
        name="extract_document",
        description=(
            "Extract text, metadata, page/slide boundaries, headings, tables, image references, "
            "and extraction warnings from PDF, PPTX, DOCX, Markdown, TXT, URL, or raw topic text."
        ),
        annotations=read_only,
    )
    def extract_document_tool(
        source: str,
        is_raw_text: bool = False,
        source_name: str | None = None,
        enable_ocr: bool | None = None,
    ) -> dict[str, Any]:
        return run_extract_document(
            source,
            is_raw_text=is_raw_text,
            source_name=source_name,
            enable_ocr=enable_ocr,
            settings=cfg,
        )

    @mcp.tool(
        name="analyse_content",
        description=(
            "Analyze extracted document content (or topic text) into main topics, subtopics, "
            "prerequisites, concept dependencies, definitions, formulas, examples, relationships, "
            "suggested diagrams, and uncertainties."
        ),
    )
    def analyse_content_tool(
        extracted_content: dict[str, Any] | list[dict[str, Any]] | str,
        learner_level: str | None = None,
        subject: str | None = None,
        depth_preference: str | None = None,
    ) -> dict[str, Any]:
        return run_analyse_content(
            extracted_content,
            learner_level=learner_level,
            subject=subject,
            depth_preference=depth_preference,
            settings=cfg,
        )

    @mcp.tool(
        name="generate_notes",
        description=(
            "Compose structured pedagogical notes (canonical Notebook JSON) from extracted/analyzed "
            "content, or validate and enrich agent-supplied `structured_notes` directly."
        ),
    )
    def generate_notes_tool(
        source_content: dict[str, Any] | list[dict[str, Any]] | str | None = None,
        structured_notes: dict[str, Any] | None = None,
        analysis: dict[str, Any] | None = None,
        learner_level: str | None = None,
        note_mode: str = "comprehensive",
        desired_depth: str | None = None,
        theme: str | None = None,
        title: str | None = None,
        subject: str | None = None,
        additional_instructions: str | None = None,
    ) -> dict[str, Any]:
        return run_generate_notes(
            source_content,
            structured_notes=structured_notes,
            analysis=analysis,
            learner_level=learner_level,
            note_mode=note_mode,
            desired_depth=desired_depth,
            theme=theme,
            title=title,
            subject=subject,
            additional_instructions=additional_instructions,
            settings=cfg,
        )

    @mcp.tool(
        name="create_visual_plan",
        description=(
            "Analyze concepts in a canonical Notebook JSON to classify visual value "
            "(essential, helpful, optional, none), assign paper placement, and build concept-specific ImagePrompts."
        ),
    )
    def create_visual_plan_tool(
        notebook: dict[str, Any],
        include_optional: bool = False,
    ) -> dict[str, Any]:
        return run_create_visual_plan(notebook, include_optional=include_optional)

    @mcp.tool(
        name="generate_illustration",
        description=(
            "Generate a concept-specific hand-drawn raster illustration using the configured "
            "provider (openai, gemini, local_sd, local_flux) or accept a host-LLM pregenerated image "
            "(`pregenerated_image_base64` / `pregenerated_asset_path`). When no API key is configured, "
            "returns `compiled_prompt` so the calling LLM can draw it natively."
        ),
        annotations=write_local,
    )
    def generate_illustration_tool(
        subject: str,
        concept_name: str | None = None,
        educational_objective: str | None = None,
        visual_elements: list[str] | None = None,
        style: str = "hand_drawn_scientific_illustration",
        aspect_ratio: str = "4:3",
        labels: list[str] | None = None,
        annotations: list[str] | None = None,
        placement: str = "beside_explanation",
        image_provider: str | None = None,
        image_quality: str | None = None,
        transparent_background: bool = False,
        pregenerated_asset_path: str | None = None,
        pregenerated_image_base64: str | None = None,
    ) -> dict[str, Any]:
        return run_generate_illustration(
            subject,
            concept_name=concept_name,
            educational_objective=educational_objective,
            visual_elements=visual_elements,
            style=style,
            aspect_ratio=aspect_ratio,
            labels=labels,
            annotations=annotations,
            placement=placement,
            image_provider=image_provider,
            image_quality=image_quality,
            transparent_background=transparent_background,
            pregenerated_asset_path=pregenerated_asset_path,
            pregenerated_image_base64=pregenerated_image_base64,
            settings=cfg,
        )

    @mcp.tool(
        name="attach_illustration",
        description=(
            "Attach and QC-cache an unlabelled illustration generated natively by the host LLM "
            "(ChatGPT, Claude, Gemini) via `image_base64` (raw or data URI) or `image_path` without requiring "
            "any external image API key. Returns a cached `pregenerated_asset_path` ready for notebooks."
        ),
        annotations=write_local,
    )
    def attach_illustration_tool(
        concept_name: str = "Illustration",
        image_base64: str | None = None,
        image_path: str | None = None,
        subject: str | None = None,
        style: str = "hand_drawn_scientific_illustration",
        aspect_ratio: str = "4:3",
        labels: list[str] | None = None,
        annotations: list[str] | None = None,
        placement: str = "beside_explanation",
    ) -> dict[str, Any]:
        return run_attach_illustration(
            concept_name=concept_name,
            image_base64=image_base64,
            image_path=image_path,
            subject=subject,
            style=style,
            aspect_ratio=aspect_ratio,
            labels=labels,
            annotations=annotations,
            placement=placement,
            settings=cfg,
        )

    @mcp.tool(
        name="generate_diagram",
        description=(
            "Generate a validated SVG educational diagram (flowchart, concept_map, mind_map, "
            "timeline, comparison, process, math_illustration, or annotated_illustration)."
        ),
    )
    def generate_diagram_tool(
        concept: str,
        diagram_type: str = "concept_map",
        labels: list[str] | None = None,
        relationships: list[list[str] | dict[str, str]] | None = None,
        style: str | None = None,
        title: str | None = None,
        parameters: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return run_generate_diagram(
            concept=concept,
            diagram_type=diagram_type,
            labels=labels,
            relationships=relationships,
            style=style,
            title=title,
            parameters=parameters,
        )

    @mcp.tool(
        name="render_handwriting",
        description=(
            "Render exact educational text into the configured handwritten SVG glyph-outline path layer "
            "and flowing kinematic HTML representation without losing exact spelling."
        ),
    )
    def render_handwriting_tool(
        text: str,
        handwriting_style: dict[str, Any] | str | None = None,
        role: str = "body",
        font_size_px: float = 22.0,
        max_width_px: float = 680.0,
        highlight_terms: list[str] | None = None,
    ) -> dict[str, Any]:
        return run_render_handwriting(
            text,
            handwriting_style=handwriting_style,
            role=role,
            font_size_px=font_size_px,
            max_width_px=max_width_px,
            highlight_terms=highlight_terms,
        )

    @mcp.tool(
        name="compose_page",
        description=(
            "Arrange handwritten explanations, generated illustrations, vector diagrams, and margin "
            "annotations into a balanced paper layout (compact, descriptive, or revision)."
        ),
    )
    def compose_page_tool(
        notebook: dict[str, Any],
        content_density: str | None = None,
        theme: str | None = None,
        page_size: str | None = None,
        orientation: str | None = None,
        page_flow: str | None = None,
        minimize_blank_space: bool | None = None,
        handwriting_style: dict[str, Any] | str | None = None,
    ) -> dict[str, Any]:
        return run_compose_page(
            notebook,
            content_density=content_density,
            theme=theme,
            page_size=page_size,
            orientation=orientation,
            page_flow=page_flow,
            minimize_blank_space=minimize_blank_space,
            handwriting_style=handwriting_style,
        )

    @mcp.tool(
        name="render_notes",
        description=(
            "Paginate and render a canonical Notebook JSON into HTML, Markdown, SVG diagram assets, "
            "and page layout metadata using one of InkMind's visual themes."
        ),
    )
    def render_notes_tool(
        notebook: dict[str, Any],
        theme: str | None = None,
        page_size: str | None = None,
        width_mm: float | None = None,
        height_mm: float | None = None,
        dpi: int | None = None,
        show_page_numbers: bool | None = None,
        show_source_references: bool | None = None,
    ) -> dict[str, Any]:
        return run_render_notes(
            notebook,
            theme=theme,
            page_size=page_size,
            width_mm=width_mm,
            height_mm=height_mm,
            dpi=dpi,
            show_page_numbers=show_page_numbers,
            show_source_references=show_source_references,
            settings=cfg,
        )

    @mcp.tool(
        name="preview_notebook",
        description=(
            "Generate PNG preview pages of a notebook for visual inspection (set `return_base64=True` "
            "for remote web LLMs) and optionally run the vision-model QA reviewer when configured."
        ),
        annotations=write_local,
    )
    def preview_notebook_tool(
        notebook: dict[str, Any],
        output_dir: str | None = None,
        dpi: int = 120,
        run_vision_review: bool = False,
        return_base64: bool = False,
    ) -> dict[str, Any]:
        return run_preview_notebook(
            notebook,
            output_dir=output_dir,
            dpi=dpi,
            run_vision_review=run_vision_review,
            return_base64=return_base64,
            settings=cfg,
        )

    @mcp.tool(
        name="update_notebook_style",
        description=(
            "Change visual theme, content density (compact/descriptive/revision), handwriting style, "
            "page size, and orientation on a Notebook without regenerating educational content."
        ),
    )
    def update_notebook_style_tool(
        notebook: dict[str, Any],
        theme: str | None = None,
        content_density: str | None = None,
        handwriting_style: dict[str, Any] | str | None = None,
        page_size: str | None = None,
        orientation: str | None = None,
        page_flow: str | None = None,
        minimize_blank_space: bool | None = None,
        custom_theme: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return run_update_notebook_style(
            notebook,
            theme=theme,
            content_density=content_density,
            handwriting_style=handwriting_style,
            page_size=page_size,
            orientation=orientation,
            page_flow=page_flow,
            minimize_blank_space=minimize_blank_space,
            custom_theme=custom_theme,
        )

    @mcp.tool(
        name="export_notes",
        description=(
            "Export a rendered or canonical notebook to requested formats "
            "(pdf, png, svg, html, markdown) within the sandboxed output directory."
        ),
    )
    def export_notes_tool(
        rendered_or_notebook: dict[str, Any],
        formats: list[str] | None = None,
        output_dir: str | None = None,
        base_name: str | None = None,
        dpi: int | None = None,
    ) -> dict[str, Any]:
        return run_export_notes(
            rendered_or_notebook,
            formats=formats,
            output_dir=output_dir,
            base_name=base_name,
            dpi=dpi,
            settings=cfg,
        )

    @mcp.tool(
        name="create_notebook",
        description=(
            "End-to-end InkMind 2.0 orchestration: extract sources (or accept agent-prepared "
            "structured_notes), create visual plans, generate illustrations (when configured), "
            "render handwriting & paper spreads (compact default or descriptive), export, and validate."
        ),
    )
    def create_notebook_tool(
        sources: list[str] | str,
        is_raw_text: bool = False,
        formats: list[str] | None = None,
        export_formats: list[str] | None = None,
        theme: str | None = None,
        content_density: str = "compact",
        image_generation: bool = True,
        image_provider: str | None = None,
        image_quality: str | None = None,
        handwriting_style: dict[str, Any] | str | None = None,
        learner_level: str | None = None,
        note_mode: str = "comprehensive",
        page_size: str | None = None,
        orientation: str | None = None,
        page_flow: str | None = None,
        minimize_blank_space: bool | None = None,
        include_optional_illustrations: bool = False,
        output_dir: str | None = None,
        base_name: str | None = None,
        title: str | None = None,
        subject: str | None = None,
        additional_instructions: str | None = None,
        structured_notes: dict[str, Any] | None = None,
        enable_ocr: bool | None = None,
        run_vision_review: bool = False,
    ) -> dict[str, Any]:
        return run_create_notebook(
            sources,
            is_raw_text=is_raw_text,
            formats=formats,
            export_formats=export_formats,
            theme=theme,
            content_density=content_density,
            image_generation=image_generation,
            image_provider=image_provider,
            image_quality=image_quality,
            handwriting_style=handwriting_style,
            learner_level=learner_level,
            note_mode=note_mode,
            page_size=page_size,
            orientation=orientation,
            page_flow=page_flow,
            minimize_blank_space=minimize_blank_space,
            include_optional_illustrations=include_optional_illustrations,
            output_dir=output_dir,
            base_name=base_name,
            title=title,
            subject=subject,
            additional_instructions=additional_instructions,
            structured_notes=structured_notes,
            enable_ocr=enable_ocr,
            run_vision_review=run_vision_review,
            settings=cfg,
        )

    @mcp.tool(
        name="validate_notebook",
        description=(
            "Validate a notebook and its exports for educational accuracy, source concept coverage, "
            "LaTeX balance, image/diagram quality, page utilization, and export file integrity."
        ),
    )
    def validate_notebook_tool(
        notebook: dict[str, Any],
        source_documents: list[dict[str, Any]] | None = None,
        rendered_pages: list[dict[str, Any]] | None = None,
        rendered_html: str | None = None,
        export_paths: dict[str, str | list[str]] | None = None,
        run_vision_review: bool = False,
    ) -> dict[str, Any]:
        return run_validate_notebook(
            notebook,
            source_documents=source_documents,
            rendered_pages=rendered_pages,
            rendered_html=rendered_html,
            export_paths=export_paths,
            run_vision_review=run_vision_review,
            settings=cfg,
        )

    @mcp.tool(
        name="parse_skill_command",
        description=(
            "Parse unified `/inkmind <flags/keywords> <topic or files>` slash commands or preset shortcuts "
            "(`/inkmind-help`, `/inkmind-pdf`, `/inkmind-illustrated`, `/inkmind-compact`, "
            "`/inkmind-revision`, `/inkmind-diagrams`, `/inkmind-restyle`) into structured InkMind parameters."
        ),
        annotations=read_only,
    )
    def parse_skill_command_tool(raw_command: str) -> dict[str, Any]:
        return run_parse_skill_command(raw_command)

    return mcp


def build_transport_security(
    *,
    host: str,
    port: int,
    allowed_hosts: list[str] | None = None,
    allow_remote_hosts: bool = False,
    settings: InkMindSettings | None = None,
) -> TransportSecuritySettings | None:
    """Resolve HTTP transport security for local or tunneled/remote MCP connectors."""
    cfg = settings or InkMindSettings()
    if allow_remote_hosts or cfg.mcp_allow_remote_hosts:
        return TransportSecuritySettings(enable_dns_rebinding_protection=False)

    merged_hosts = [*cfg.parsed_mcp_allowed_hosts(), *(allowed_hosts or [])]
    if merged_hosts:
        base_hosts = [
            "127.0.0.1",
            "localhost",
            f"127.0.0.1:{port}",
            f"localhost:{port}",
            "127.0.0.1:*",
            "localhost:*",
        ]
        for h in merged_hosts:
            clean = h.strip()
            if clean:
                base_hosts.append(clean)
                if ":" not in clean:
                    base_hosts.append(f"{clean}:*")
        return TransportSecuritySettings(
            enable_dns_rebinding_protection=True,
            allowed_hosts=list(dict.fromkeys(base_hosts)),
        )
    if host in {"0.0.0.0", "::"}:
        return TransportSecuritySettings(enable_dns_rebinding_protection=False)
    return None


def run_mcp_server(
    *,
    transport: Literal["stdio", "sse", "streamable-http"] = "stdio",
    host: str = "127.0.0.1",
    port: int = 8000,
    allowed_hosts: list[str] | None = None,
    allow_remote_hosts: bool = False,
    stateless_http: bool = False,
    settings: InkMindSettings | None = None,
) -> None:
    """Create and run the InkMind MCP server for local stdio or remote web HTTP/SSE clients."""
    cfg = settings or InkMindSettings()
    server = create_mcp_server(cfg)
    if transport == "stdio":
        server.run(transport="stdio")
        return

    transport_security = build_transport_security(
        host=host,
        port=port,
        allowed_hosts=allowed_hosts,
        allow_remote_hosts=allow_remote_hosts,
        settings=cfg,
    )
    common_kwargs: dict[str, Any] = {
        "host": host,
        "port": port,
        "max_request_body_size": 16 * 1024 * 1024,
        "transport_security": transport_security,
    }
    if transport == "streamable-http":
        common_kwargs["stateless_http"] = stateless_http
    server.run(transport=transport, **common_kwargs)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the InkMind 2.0 MCP server.")
    parser.add_argument(
        "--transport",
        choices=["stdio", "sse", "streamable-http"],
        default="stdio",
        help="MCP transport protocol (default: stdio).",
    )
    parser.add_argument("--host", default="127.0.0.1", help="Bind host for HTTP/SSE transports (default: 127.0.0.1).")
    parser.add_argument("--port", type=int, default=8000, help="Bind port for HTTP/SSE transports (default: 8000).")
    parser.add_argument(
        "--allowed-hosts",
        default="",
        help="Comma-separated Host headers allowed for remote/tunneled connectors (e.g. my-app.ngrok-free.app).",
    )
    parser.add_argument(
        "--allow-remote-hosts",
        action="store_true",
        help="Disable Host/Origin DNS-rebinding rejections when running behind ngrok/Cloudflare Tunnel or reverse proxy.",
    )
    parser.add_argument(
        "--stateless-http",
        action="store_true",
        help="Run Streamable HTTP in stateless mode (recommended for ChatGPT/Claude/Gemini web connectors).",
    )
    args = parser.parse_args()

    extra_hosts = [h.strip() for h in args.allowed_hosts.split(",") if h.strip()]
    run_mcp_server(
        transport=args.transport,
        host=args.host,
        port=args.port,
        allowed_hosts=extra_hosts,
        allow_remote_hosts=args.allow_remote_hosts,
        stateless_http=args.stateless_http,
    )


if __name__ == "__main__":
    main()
