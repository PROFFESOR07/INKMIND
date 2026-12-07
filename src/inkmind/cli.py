"""Command-line interface for InkMind 2.0 extraction, visual planning, rendering, and export."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from inkmind.config import InkMindSettings, configure_logging
from inkmind.exporters.exporter import export_notebook
from inkmind.extraction.base import extract_multiple
from inkmind.handwriting.profiles import HANDWRITING_PROFILES, resolve_handwriting_style
from inkmind.imaging.manager import ImageGenerationManager
from inkmind.imaging.providers import get_image_provider
from inkmind.intelligence.analyse import analyse_content
from inkmind.intelligence.llm_provider import get_llm_provider
from inkmind.intelligence.note_composer import compose_notes
from inkmind.intelligence.quality import validate_notebook
from inkmind.intelligence.visual_planner import create_visual_plan_for_notebook
from inkmind.rendering.engine import render_notebook
from inkmind.rendering.themes import PRIMARY_V2_THEMES
from inkmind.schemas.notebook import (
    LearnerLevel,
    Notebook,
    NoteMode,
    PageLayout,
    PageSize,
    ThemeName,
)
from inkmind.schemas.visual import ContentDensity, PageFlowMode, PageOrientation
from inkmind.skill_router import install_skill_pack, parse_skill_command, render_skill_command_help


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="inkmind",
        description="InkMind 2.0 — Visual intelligence & handwritten learning notebook generator.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_build = sub.add_parser("build", help="Create and export a notebook from files or structured JSON.")
    p_build.add_argument("inputs", nargs="+", help="Input file path(s), URL(s), or a structured notebook JSON file.")
    p_build.add_argument("--from-json", action="store_true", help="Treat the input path as a canonical Notebook JSON file.")
    p_build.add_argument("--theme", default="academic_sketchbook", choices=[t.value for t in ThemeName])
    p_build.add_argument("--density", default="compact", choices=[d.value for d in ContentDensity])
    p_build.add_argument("--handwriting", default=None, choices=list(HANDWRITING_PROFILES.keys()))
    p_build.add_argument("--image-provider", default="none", help="none | host_llm | openai | gemini | local_sd | local_flux")
    p_build.add_argument("--image-quality", default="standard", choices=["standard", "high"])
    p_build.add_argument("--no-images", action="store_true", help="Disable visual planning/image generation.")
    p_build.add_argument("--level", default=None, choices=[lvl.value for lvl in LearnerLevel])
    p_build.add_argument("--mode", default="comprehensive", choices=[m.value for m in NoteMode])
    p_build.add_argument("--page-size", default="A4_portrait", choices=[p.value for p in PageSize])
    p_build.add_argument("--orientation", default="portrait", choices=[o.value for o in PageOrientation])
    p_build.add_argument("--flow", default="continuous", choices=[f.value for f in PageFlowMode], help="continuous (minimize blank space) | topic_aligned")
    p_build.add_argument("--no-minimize-blank-space", action="store_true", help="Disable cross-page topic splitting.")
    p_build.add_argument("--include-optional", action="store_true", help="Also generate plans for optional illustrations.")
    p_build.add_argument("--formats", nargs="+", default=["pdf", "png", "svg", "html", "markdown"])
    p_build.add_argument("--output-dir", default="./output")
    p_build.add_argument("--title", default=None)
    p_build.add_argument("--subject", default=None)

    p_cmd = sub.add_parser("command", help="Parse (and optionally execute) a `/inkmind*` slash command.")
    p_cmd.add_argument("raw_command", help='Slash command string, e.g. "/inkmind illustrated flow battle of panipat"')
    p_cmd.add_argument("--execute", action="store_true", help="Run create_notebook immediately for parsed command inputs.")

    p_inst = sub.add_parser("install-skills", help="Install InkMind `/inkmind*` slash-command skills.")
    p_inst.add_argument(
        "--targets",
        nargs="+",
        default=["workspace_agents", "antigravity_global"],
        choices=["workspace_agents", "antigravity_global", "codex_global", "claude_workspace", "claude_global"],
    )

    sub.add_parser("themes", help="List InkMind 2.0 visual themes.")
    sub.add_parser("help", help="Show `/inkmind*` slash commands, feature flags, keywords, and CLI help.")

    p_mcp = sub.add_parser("serve", help="Start the InkMind 2.0 MCP server.")
    p_mcp.add_argument("--transport", default="stdio", choices=["stdio", "sse", "streamable-http"])
    p_mcp.add_argument("--host", default="127.0.0.1", help="Bind host for HTTP/SSE transports.")
    p_mcp.add_argument("--port", type=int, default=8000, help="Bind port for HTTP/SSE transports.")
    p_mcp.add_argument("--allowed-hosts", default="", help="Comma-separated Host headers for tunneled web MCP clients.")
    p_mcp.add_argument("--allow-remote-hosts", action="store_true", help="Allow remote tunnel hosts (ngrok/Cloudflare Tunnel).")
    p_mcp.add_argument("--stateless-http", action="store_true", help="Run Streamable HTTP in stateless mode for web connectors.")

    args = parser.parse_args(argv)
    settings = InkMindSettings(
        workspace_roots=[Path.cwd()],
        output_dir=Path(getattr(args, "output_dir", "./output")),
    )
    configure_logging(settings.log_level)

    if args.command == "themes":
        for key, spec in PRIMARY_V2_THEMES.items():
            print(f"- {key.value}: {spec.display_name} — {spec.description}")
        return 0

    if args.command == "help":
        print(render_skill_command_help())
        return 0

    if args.command == "install-skills":
        repo_root = Path(__file__).resolve().parents[2]
        res = install_skill_pack(repo_root, targets=args.targets)
        print(json.dumps(res, indent=2))
        return 0

    if args.command == "command":
        plan = parse_skill_command(args.raw_command)
        if plan.action == "help":
            print(render_skill_command_help())
            return 0
        print(plan.model_dump_json(indent=2))
        if args.execute and plan.topic_or_inputs:
            from inkmind.mcp.tools.create import run_create_notebook

            result = run_create_notebook(
                plan.topic_or_inputs,
                is_raw_text=not plan.is_file_or_url,
                theme=plan.theme,
                content_density=plan.content_density,
                image_generation=plan.image_generation,
                image_provider=plan.image_provider,
                image_quality=plan.image_quality,
                handwriting_style=plan.handwriting_style,
                learner_level=plan.learner_level,
                note_mode=plan.note_mode,
                page_size=plan.page_size,
                orientation=plan.orientation,
                page_flow=plan.page_flow,
                minimize_blank_space=plan.minimize_blank_space,
                include_optional_illustrations=plan.include_optional_illustrations,
                export_formats=plan.export_formats,
                output_dir=plan.output_dir or str(settings.output_dir),
                run_vision_review=plan.run_preview_qa,
                settings=settings,
            )
            print(json.dumps(result["processing_summary"], indent=2))
            print(json.dumps(result["exports"], indent=2))
        return 0

    if args.command == "serve":
        from inkmind.mcp.server import run_mcp_server

        extra_hosts = [h.strip() for h in args.allowed_hosts.split(",") if h.strip()]
        run_mcp_server(
            transport=args.transport,
            host=args.host,
            port=args.port,
            allowed_hosts=extra_hosts,
            allow_remote_hosts=args.allow_remote_hosts,
            stateless_http=args.stateless_http,
            settings=settings,
        )
        return 0

    if args.command == "build":
        theme_enum = ThemeName(args.theme)
        density_enum = ContentDensity(args.density)
        layout = PageLayout.model_validate(
            {
                "page_size": args.page_size,
                "orientation": args.orientation,
                "content_density": density_enum.value,
                "page_flow": PageFlowMode(args.flow).value,
                "minimize_blank_space": not args.no_minimize_blank_space,
                "dpi": settings.default_dpi,
            }
        )
        hw = resolve_handwriting_style(args.handwriting, theme=theme_enum)

        if args.from_json:
            json_path = Path(args.inputs[0]).resolve()
            raw_data = json.loads(json_path.read_text(encoding="utf-8"))
            nb = Notebook.model_validate(raw_data)
            nb = compose_notes(
                structured_notes=nb,
                theme=theme_enum,
                page_layout=layout,
                title=args.title,
                subject=args.subject,
            )
            docs = None
        else:
            docs = extract_multiple(args.inputs, settings=settings)
            lvl = LearnerLevel(args.level) if args.level else None
            mode = NoteMode(args.mode)
            llm = get_llm_provider(settings)
            analysis = analyse_content(
                docs,
                learner_level=lvl,
                subject=args.subject,
                depth_preference=mode,
                llm_provider=llm,
            )
            nb = compose_notes(
                docs,
                analysis=analysis,
                learner_level=lvl,
                note_mode=mode,
                theme=theme_enum,
                page_layout=layout,
                title=args.title,
                subject=args.subject,
                llm_provider=llm,
            )

        nb.content_density = density_enum
        nb.handwriting_style = hw
        if not args.no_images:
            nb, _ = create_visual_plan_for_notebook(nb, include_optional=args.include_optional)
            img_provider = get_image_provider(settings, provider_override=args.image_provider)
            img_mgr = ImageGenerationManager(provider=img_provider, settings=settings)
            img_mgr.populate_notebook_illustrations(nb, enabled=True, quality=args.image_quality)

        bundle = render_notebook(
            nb,
            theme=theme_enum,
            page_layout=layout,
            content_density=density_enum,
            handwriting_style=hw,
            embed_html_assets=True,
        )
        exports = export_notebook(
            bundle,
            formats=args.formats,
            output_dir=args.output_dir,
            settings=settings,
        )
        report = validate_notebook(
            bundle.notebook,
            source_documents=docs,
            rendered_pages=bundle.pages,
            rendered_html=bundle.interactive_html,
            export_paths=exports,
        )
        print(report.summary)
        for fmt, val in exports.items():
            print(f"  {fmt}: {val}")
        return 0 if report.passed else 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
