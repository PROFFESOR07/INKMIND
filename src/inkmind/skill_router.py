"""Unified slash-command, feature flag, and natural keyword router for InkMind skills.

Supports one unified `/inkmind <keywords/flags> <topic or files>` command that routes
all features and subfeatures, as well as dedicated shortcut commands (`/inkmind-illustrated`,
`/inkmind-compact`, `/inkmind-revision`, `/inkmind-diagrams`, `/inkmind-pdf`, `/inkmind-restyle`).
"""

from __future__ import annotations

import shlex
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field

SUPPORTED_COMMAND_PREFIXES = (
    "/inkmind",
    "/inkmind-pdf",
    "/inkmind-illustrated",
    "/inkmind-compact",
    "/inkmind-revision",
    "/inkmind-diagrams",
    "/inkmind-flow",
    "/inkmind-restyle",
    "/inkmind-help",
)

THEME_ALIASES: dict[str, str] = {
    "academic_sketchbook": "academic_sketchbook",
    "academic": "academic_sketchbook",
    "sketchbook": "academic_sketchbook",
    "colourful_whiteboard": "colourful_whiteboard",
    "colorful_whiteboard": "colourful_whiteboard",
    "whiteboard": "colourful_whiteboard",
    "markers": "colourful_whiteboard",
    "engineering_journal": "engineering_journal",
    "engineering": "engineering_journal",
    "blueprint": "engineering_journal",
    "grid": "engineering_journal",
    "illustrated_science_notebook": "illustrated_science_notebook",
    "science": "illustrated_science_notebook",
    "archival": "illustrated_science_notebook",
    "personal_study_journal": "personal_study_journal",
    "journal": "personal_study_journal",
    "personal": "personal_study_journal",
    "cozy": "personal_study_journal",
    "custom": "custom",
    # v1 aliases
    "minimal_notebook": "minimal_notebook",
    "whiteboard_classroom": "whiteboard_classroom",
    "engineering_notes": "engineering_notes",
    "visual_mind_map": "visual_mind_map",
}


class InkMindCommandPlan(BaseModel):
    """Structured execution parameters resolved from a `/inkmind*` slash command."""

    raw_command: str
    invoked_command: str = "/inkmind"
    action: str = "create"  # create | restyle | preview | help
    topic_or_inputs: list[str] = Field(default_factory=list)
    is_file_or_url: bool = False
    theme: str = "academic_sketchbook"
    content_density: str = "compact"
    page_flow: str = "continuous"
    minimize_blank_space: bool = True
    learner_level: str | None = None
    note_mode: str = "comprehensive"
    handwriting_style: str | None = None
    page_size: str = "A4_portrait"
    orientation: str = "portrait"
    image_generation: bool = True
    include_optional_illustrations: bool = False
    image_provider: str | None = None
    image_quality: str = "standard"
    diagram_focus: bool = False
    requested_diagram_types: list[str] = Field(default_factory=list)
    export_formats: list[str] = Field(default_factory=lambda: ["pdf", "png", "svg", "html", "markdown"])
    output_dir: str | None = None
    run_preview_qa: bool = False
    recognized_features: list[str] = Field(default_factory=list)


def _strip_filler_prepositions(tokens: list[str]) -> list[str]:
    cleaned = list(tokens)
    while cleaned and cleaned[0].lower() in {"on", "for", "about", "topic", "regarding"}:
        cleaned.pop(0)
    return cleaned


def _looks_like_path_or_url(token: str) -> bool:
    tl = token.lower()
    if tl.startswith(("http://", "https://")):
        return True
    if "/" in token or "\\" in token:
        return True
    return Path(token).suffix.lower() in {".pdf", ".pptx", ".docx", ".md", ".txt", ".json", ".png"}


def parse_skill_command(raw_command: str) -> InkMindCommandPlan:
    """Parse any `/inkmind*` slash command, flags, and natural feature keywords."""
    text = (raw_command or "").strip()
    try:
        tokens = shlex.split(text)
    except ValueError:
        tokens = text.split()

    plan = InkMindCommandPlan(raw_command=raw_command)
    theme_explicit = False
    density_explicit = False

    if tokens and tokens[0].lower().lstrip("/") in {p.lstrip("/") for p in SUPPORTED_COMMAND_PREFIXES}:
        cmd_tok = "/" + tokens.pop(0).lower().lstrip("/")
        plan.invoked_command = cmd_tok
        if cmd_tok == "/inkmind-illustrated":
            plan.theme = "illustrated_science_notebook"
            plan.content_density = "descriptive"
            plan.include_optional_illustrations = True
            plan.image_generation = True
            plan.image_quality = "high"
            plan.recognized_features.append("preset:illustrated")
        elif cmd_tok == "/inkmind-compact":
            plan.content_density = "compact"
            plan.page_flow = "continuous"
            plan.minimize_blank_space = True
            plan.recognized_features.append("preset:compact-flow")
        elif cmd_tok == "/inkmind-revision":
            plan.content_density = "revision"
            plan.note_mode = "revision"
            plan.learner_level = "exam_revision"
            plan.page_flow = "continuous"
            plan.minimize_blank_space = True
            plan.recognized_features.append("preset:revision")
        elif cmd_tok == "/inkmind-diagrams":
            plan.diagram_focus = True
            plan.image_generation = False
            plan.requested_diagram_types = ["concept_map", "flowchart", "timeline", "comparison"]
            plan.recognized_features.append("preset:diagrams")
        elif cmd_tok == "/inkmind-flow":
            plan.page_flow = "continuous"
            plan.minimize_blank_space = True
            plan.recognized_features.append("preset:continuous-flow")
        elif cmd_tok == "/inkmind-restyle":
            plan.action = "restyle"
            plan.recognized_features.append("preset:restyle")
        elif cmd_tok == "/inkmind-pdf":
            plan.export_formats = ["pdf", "png", "html", "markdown", "svg"]
            plan.page_flow = "continuous"
            plan.minimize_blank_space = True
            plan.recognized_features.append("preset:pdf")
        elif cmd_tok == "/inkmind-help":
            plan.action = "help"
            plan.recognized_features.append("help")

    if not tokens:
        if plan.invoked_command in {"/inkmind", "/inkmind-help"}:
            plan.action = "help"
        return plan

    remainder: list[str] = []
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        low = tok.lower()

        # Key=Value inline flags (e.g. theme=whiteboard provider=gemini)
        if "=" in tok and not low.startswith(("http://", "https://")):
            k, v = tok.split("=", 1)
            kl, vl = k.lstrip("-").lower(), v.strip().lower()
            if kl == "theme" and vl in THEME_ALIASES:
                plan.theme = THEME_ALIASES[vl]
                theme_explicit = True
                plan.recognized_features.append(f"theme:{plan.theme}")
                i += 1
                continue
            if kl in {"density", "mode"} and vl in {"compact", "descriptive", "revision"}:
                plan.content_density = vl
                density_explicit = True
                plan.recognized_features.append(f"density:{vl}")
                i += 1
                continue
            if kl in {"flow", "page_flow"} and vl in {"continuous", "topic_aligned"}:
                plan.page_flow = vl
                plan.minimize_blank_space = vl == "continuous"
                plan.recognized_features.append(f"flow:{vl}")
                i += 1
                continue
            if kl in {"provider", "image_provider"}:
                plan.image_provider = vl
                plan.image_generation = vl not in {"none", "off"}
                plan.recognized_features.append(f"provider:{vl}")
                i += 1
                continue
            if kl == "level" and vl in {"beginner", "intermediate", "advanced", "exam_revision"}:
                plan.learner_level = vl
                plan.recognized_features.append(f"level:{vl}")
                i += 1
                continue
            if kl in {"quality", "image_quality"} and vl in {"standard", "high"}:
                plan.image_quality = vl
                plan.recognized_features.append(f"quality:{vl}")
                i += 1
                continue
            if kl == "formats":
                plan.export_formats = [f.strip().lower() for f in v.split(",") if f.strip()]
                plan.recognized_features.append(f"formats:{','.join(plan.export_formats)}")
                i += 1
                continue

        # Standard CLI-style --flags
        if low in {"--help", "-h", "help"} and len(tokens) == 1:
            plan.action = "help"
            plan.recognized_features.append("help")
            i += 1
            continue
        if low in {"--restyle", "restyle"}:
            plan.action = "restyle"
            plan.recognized_features.append("action:restyle")
            i += 1
            continue
        if low in {"--preview", "preview"}:
            plan.run_preview_qa = True
            plan.recognized_features.append("preview")
            i += 1
            continue
        if low in {"--illustrated", "--illustration-heavy", "illustrated", "illustration-heavy", "illustrations", "pictures", "sketches"}:
            plan.include_optional_illustrations = True
            plan.image_generation = True
            plan.image_quality = "high"
            if not theme_explicit:
                plan.theme = "illustrated_science_notebook"
            if not density_explicit:
                plan.content_density = "descriptive"
            plan.recognized_features.append("illustrated")
            i += 1
            continue
        if low in {"--diagrams", "--diagrams-only", "diagrams", "diagram-heavy", "flowchart", "flowcharts", "timeline", "timelines", "mindmap"}:
            plan.diagram_focus = True
            if low in {"flowchart", "flowcharts"}:
                plan.requested_diagram_types.append("flowchart")
            elif low in {"timeline", "timelines"}:
                plan.requested_diagram_types.append("timeline")
            elif low == "mindmap":
                plan.requested_diagram_types.append("mind_map")
            if low in {"--diagrams-only"}:
                plan.image_generation = False
            plan.recognized_features.append("diagrams")
            i += 1
            continue
        if low in {"--no-images", "no-images", "text-only"}:
            plan.image_generation = False
            plan.recognized_features.append("no-images")
            i += 1
            continue
        if low in {"--flow", "--continuous", "--minimize-blank-space", "--pack", "continuous", "flow", "pack", "no-blank-space"}:
            plan.page_flow = "continuous"
            plan.minimize_blank_space = True
            plan.recognized_features.append("flow:continuous")
            i += 1
            continue
        if low in {"--topic-per-page", "--topic-aligned", "--atomic-pages", "topic-per-page"}:
            plan.page_flow = "topic_aligned"
            plan.minimize_blank_space = False
            plan.recognized_features.append("flow:topic_aligned")
            i += 1
            continue
        if low in {"--compact", "compact"}:
            plan.content_density = "compact"
            density_explicit = True
            plan.recognized_features.append("density:compact")
            i += 1
            continue
        if low in {"--descriptive", "--detailed", "--deep", "descriptive", "detailed"}:
            plan.content_density = "descriptive"
            density_explicit = True
            plan.recognized_features.append("density:descriptive")
            i += 1
            continue
        if low in {"--revision", "--cheatsheet", "--cram", "revision", "cheatsheet", "cram"}:
            plan.content_density = "revision"
            plan.note_mode = "revision"
            plan.learner_level = "exam_revision"
            density_explicit = True
            plan.recognized_features.append("density:revision")
            i += 1
            continue
        if low in {"--landscape", "landscape"}:
            plan.orientation = "landscape"
            plan.page_size = "A4_landscape"
            plan.recognized_features.append("orientation:landscape")
            i += 1
            continue
        if low in {"--portrait", "portrait"}:
            plan.orientation = "portrait"
            plan.page_size = "A4_portrait"
            plan.recognized_features.append("orientation:portrait")
            i += 1
            continue
        if low in {"--letter", "letter", "us_letter"}:
            plan.page_size = "US_letter"
            plan.recognized_features.append("page_size:US_letter")
            i += 1
            continue
        if low in {"--a4", "a4"}:
            plan.page_size = "A4_landscape" if plan.orientation == "landscape" else "A4_portrait"
            plan.recognized_features.append(f"page_size:{plan.page_size}")
            i += 1
            continue
        if low in {"--pdf-only", "pdf-only"}:
            plan.export_formats = ["pdf"]
            plan.recognized_features.append("formats:pdf")
            i += 1
            continue
        if low in {"--beginner", "beginner", "eli5"}:
            plan.learner_level = "beginner"
            plan.recognized_features.append("level:beginner")
            i += 1
            continue
        if low in {"--intermediate", "intermediate"}:
            plan.learner_level = "intermediate"
            plan.recognized_features.append("level:intermediate")
            i += 1
            continue
        if low in {"--advanced", "advanced", "rigorous"}:
            plan.learner_level = "advanced"
            plan.recognized_features.append("level:advanced")
            i += 1
            continue

        # Multi-word keyword aliases in natural phrasing
        if i + 1 < len(tokens):
            two = f"{low} {tokens[i + 1].lower()}"
            if two in {"concept map", "mind map"}:
                plan.diagram_focus = True
                plan.requested_diagram_types.append(two.replace(" ", "_"))
                plan.recognized_features.append(f"diagram:{two}")
                i += 2
                continue
            if two in {"cheat sheet", "exam revision"}:
                plan.content_density = "revision"
                plan.note_mode = "revision"
                plan.learner_level = "exam_revision"
                density_explicit = True
                plan.recognized_features.append("density:revision")
                i += 2
                continue
            if two in {"continuous flow", "pack pages", "blank space"}:
                plan.page_flow = "continuous"
                plan.minimize_blank_space = True
                plan.recognized_features.append("flow:continuous")
                i += 2
                continue
            if two in {"illustration heavy"}:
                plan.include_optional_illustrations = True
                plan.image_generation = True
                plan.image_quality = "high"
                if not theme_explicit:
                    plan.theme = "illustrated_science_notebook"
                if not density_explicit:
                    plan.content_density = "descriptive"
                plan.recognized_features.append("illustrated")
                i += 2
                continue

        # Flag + value pairs
        if low in {"--theme", "--style"} and i + 1 < len(tokens):
            val = tokens[i + 1].lower()
            plan.theme = THEME_ALIASES.get(val, val)
            theme_explicit = True
            plan.recognized_features.append(f"theme:{plan.theme}")
            i += 2
            continue
        if low in {"--density"} and i + 1 < len(tokens):
            plan.content_density = tokens[i + 1].lower()
            density_explicit = True
            plan.recognized_features.append(f"density:{plan.content_density}")
            i += 2
            continue
        if low in {"--flow"} and i + 1 < len(tokens):
            plan.page_flow = tokens[i + 1].lower()
            plan.minimize_blank_space = plan.page_flow == "continuous"
            plan.recognized_features.append(f"flow:{plan.page_flow}")
            i += 2
            continue
        if low in {"--level"} and i + 1 < len(tokens):
            plan.learner_level = tokens[i + 1].lower()
            plan.recognized_features.append(f"level:{plan.learner_level}")
            i += 2
            continue
        if low in {"--provider"} and i + 1 < len(tokens):
            plan.image_provider = tokens[i + 1].lower()
            plan.image_generation = plan.image_provider not in {"none", "off"}
            plan.recognized_features.append(f"provider:{plan.image_provider}")
            i += 2
            continue
        if low in {"--quality"} and i + 1 < len(tokens):
            plan.image_quality = tokens[i + 1].lower()
            plan.recognized_features.append(f"quality:{plan.image_quality}")
            i += 2
            continue
        if low in {"--formats"} and i + 1 < len(tokens):
            plan.export_formats = [f.strip().lower() for f in tokens[i + 1].split(",") if f.strip()]
            plan.recognized_features.append(f"formats:{','.join(plan.export_formats)}")
            i += 2
            continue
        if low in {"--output-dir"} and i + 1 < len(tokens):
            plan.output_dir = tokens[i + 1]
            i += 2
            continue

        if low in {"whiteboard", "--whiteboard", "blueprint", "--blueprint", "sketchbook", "--sketchbook", "--academic", "--engineering", "--science", "--journal", "--personal"}:
            t_key = low.lstrip("-")
            plan.theme = THEME_ALIASES[t_key]
            theme_explicit = True
            plan.recognized_features.append(f"theme:{plan.theme}")
            i += 1
            continue

        remainder.append(tok)
        i += 1

    cleaned_remainder = _strip_filler_prepositions(remainder)
    if cleaned_remainder and all(_looks_like_path_or_url(t) for t in cleaned_remainder):
        plan.topic_or_inputs = cleaned_remainder
        plan.is_file_or_url = True
    elif cleaned_remainder:
        plan.topic_or_inputs = [" ".join(cleaned_remainder)]
        plan.is_file_or_url = False

    plan.recognized_features = list(dict.fromkeys(plan.recognized_features))
    plan.requested_diagram_types = list(dict.fromkeys(plan.requested_diagram_types))
    return plan


def render_skill_command_help() -> str:
    """Return a concise reference card for `/inkmind` and companion slash commands."""
    return (
        "InkMind 2.0 Slash Commands, Keywords & CLI Reference\n"
        "===================================================\n"
        "Unified Slash Command:\n"
        "  /inkmind [features/flags] <topic or file path/URL>\n\n"
        "Feature Keywords & Flags:\n"
        "  --illustrated / illustrated     Illustration-heavy guide (illustrated_science_notebook + descriptive + include_optional)\n"
        "  --flow / continuous / pack      Minimize blank space: start next topic immediately and finish on next page (default)\n"
        "  --topic-per-page                Keep whole topic blocks starting on clean page breaks\n"
        "  --compact | --descriptive       Balanced 2-col compact spreads (default) or deep expanded guide\n"
        "  --revision / cheatsheet         Exam cram sheet (exam_revision level, dense boxes & comparisons)\n"
        "  --diagrams / timeline / mindmap Emphasize crisp InkMind vector SVG diagrams\n"
        "  --theme <sketchbook|whiteboard|engineering|science|journal>\n"
        "  --level <beginner|intermediate|advanced|exam_revision>\n"
        "  --provider <openai|gemini|local_sd|local_flux|none>  --quality <standard|high>\n"
        "  --landscape | --portrait | --a4 | --letter | --pdf-only | --preview | --help\n\n"
        "Shortcut Slash Commands:\n"
        "  /inkmind-help        Show this command & feature reference\n"
        "  /inkmind-pdf         Compact continuous-flow PDF study notes\n"
        "  /inkmind-illustrated Illustration-heavy science/visual study guide\n"
        "  /inkmind-compact     Maximum space efficiency, minimal blank space\n"
        "  /inkmind-revision    High-yield exam revision cheat sheet\n"
        "  /inkmind-diagrams    Diagram-first flowcharts, concept maps & timelines\n"
        "  /inkmind-restyle     Restyle/reflow an existing Notebook JSON without regenerating text\n\n"
        "CLI Quick Commands:\n"
        "  inkmind help                              Print this skill command guide\n"
        "  inkmind themes                            List InkMind 2.0 themes & ink specs\n"
        "  inkmind install-skills --targets ...      Install slash skills to Antigravity / Codex / Claude\n"
        '  inkmind command "<slash command>"         Parse (or --execute) any /inkmind* command\n'
        "  inkmind build <input> [options]           Build PDF/PNG/SVG/HTML/MD notebook directly\n"
        "  inkmind-mcp --transport stdio|sse|...     Start the 15-tool FastMCP server\n"
    )


def install_skill_pack(
    repo_root: Path,
    *,
    targets: list[str] | None = None,
    home_dir: Path | None = None,
) -> dict[str, list[str]]:
    """Copy InkMind's master & shortcut slash-command skills into agent skill directories."""
    import shutil

    home = home_dir or Path.home()
    source_skills_dir = repo_root / "skills"
    if not source_skills_dir.exists():
        raise FileNotFoundError(f"Portable skills directory missing: {source_skills_dir}")

    target_map: dict[str, Path] = {
        "workspace_agents": repo_root / ".agents" / "skills",
        "antigravity_global": home / ".gemini" / "config" / "skills",
        "codex_global": home / ".agents" / "skills",
        "claude_workspace": repo_root / ".claude" / "skills",
        "claude_global": home / ".claude" / "skills",
    }
    selected = targets or ["workspace_agents", "antigravity_global"]
    installed: dict[str, list[str]] = {}

    refs_src = repo_root / "references"
    for t_name in selected:
        dest_root = target_map[t_name]
        dest_root.mkdir(parents=True, exist_ok=True)
        copied: list[str] = []
        for skill_dir in sorted(p for p in source_skills_dir.iterdir() if p.is_dir()):
            skill_md = skill_dir / "SKILL.md"
            if not skill_md.exists():
                continue
            target_dir = dest_root / skill_dir.name
            target_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(skill_md, target_dir / "SKILL.md")
            if skill_dir.name == "inkmind" and refs_src.exists():
                shutil.copytree(refs_src, target_dir / "references", dirs_exist_ok=True)
            copied.append(str(target_dir))
        installed[t_name] = copied
    return installed
