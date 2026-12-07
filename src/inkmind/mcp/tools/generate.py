"""MCP tool implementation: generate_notes."""

from __future__ import annotations

from typing import Any

from inkmind.config import InkMindSettings
from inkmind.intelligence.llm_provider import get_llm_provider
from inkmind.intelligence.note_composer import compose_notes
from inkmind.schemas.notebook import (
    ContentAnalysis,
    ExtractedDocument,
    LearnerLevel,
    NoteMode,
    ThemeName,
)


def run_generate_notes(
    source_content: dict[str, Any] | list[dict[str, Any]] | str | None = None,
    *,
    structured_notes: dict[str, Any] | None = None,
    analysis: dict[str, Any] | None = None,
    learner_level: str | None = None,
    note_mode: str = "comprehensive",
    desired_depth: str | None = None,
    theme: str | None = None,
    title: str | None = None,
    subject: str | None = None,
    additional_instructions: str | None = None,
    settings: InkMindSettings | None = None,
) -> dict[str, Any]:
    """Generate or normalize structured pedagogical notes into a canonical Notebook JSON."""
    cfg = settings or InkMindSettings()
    provider = get_llm_provider(cfg)

    parsed_src: ExtractedDocument | list[ExtractedDocument] | str | None = None
    if isinstance(source_content, str):
        parsed_src = source_content
    elif isinstance(source_content, list):
        parsed_src = [ExtractedDocument.model_validate(d) for d in source_content]
    elif isinstance(source_content, dict):
        if "main_topics" in source_content and "subject" in source_content and analysis is None:
            analysis = source_content
        else:
            parsed_src = ExtractedDocument.model_validate(source_content)

    parsed_analysis = ContentAnalysis.model_validate(analysis) if analysis else None
    lvl = LearnerLevel(learner_level.lower()) if learner_level else None
    effective_mode_str = (desired_depth or note_mode or "comprehensive").lower()
    mode = NoteMode(effective_mode_str) if effective_mode_str in {m.value for m in NoteMode} else NoteMode.COMPREHENSIVE
    if desired_depth and desired_depth.lower() in {lvl_item.value for lvl_item in LearnerLevel} and lvl is None:
        lvl = LearnerLevel(desired_depth.lower())

    theme_enum = ThemeName((theme or cfg.default_theme).lower())

    notebook = compose_notes(
        parsed_src,
        analysis=parsed_analysis,
        structured_notes=structured_notes,
        learner_level=lvl,
        note_mode=mode,
        theme=theme_enum,
        instructions=additional_instructions,
        title=title,
        subject=subject,
        llm_provider=provider,
    )
    return notebook.model_dump(mode="json")
