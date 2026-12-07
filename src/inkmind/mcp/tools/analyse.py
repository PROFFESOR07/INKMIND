"""MCP tool implementation: analyse_content."""

from __future__ import annotations

from typing import Any

from inkmind.config import InkMindSettings
from inkmind.intelligence.analyse import analyse_content
from inkmind.intelligence.llm_provider import get_llm_provider
from inkmind.schemas.notebook import ExtractedDocument, LearnerLevel, NoteMode


def run_analyse_content(
    extracted_content: dict[str, Any] | list[dict[str, Any]] | str,
    *,
    learner_level: str | None = None,
    subject: str | None = None,
    depth_preference: str | None = None,
    settings: InkMindSettings | None = None,
) -> dict[str, Any]:
    """Analyze extracted content into topics, prerequisites, formulas, relationships, and diagrams."""
    cfg = settings or InkMindSettings()
    provider = get_llm_provider(cfg)

    parsed_input: ExtractedDocument | list[ExtractedDocument] | str
    if isinstance(extracted_content, str):
        parsed_input = extracted_content
    elif isinstance(extracted_content, list):
        parsed_input = [ExtractedDocument.model_validate(item) for item in extracted_content]
    else:
        parsed_input = ExtractedDocument.model_validate(extracted_content)

    lvl = LearnerLevel(learner_level.lower()) if learner_level else None
    mode = NoteMode(depth_preference.lower()) if depth_preference else None

    analysis = analyse_content(
        parsed_input,
        learner_level=lvl,
        subject=subject,
        depth_preference=mode,
        llm_provider=provider,
    )
    return analysis.model_dump(mode="json")
