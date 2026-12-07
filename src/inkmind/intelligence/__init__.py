"""Pedagogical intelligence and visual planning modules for InkMind 2.0."""

from inkmind.intelligence.analyse import analyse_content
from inkmind.intelligence.analogy_engine import suggest_analogy
from inkmind.intelligence.concept_mapper import (
    build_chapter_outline_summary,
    build_concept_hierarchy,
    extract_relationships_from_text,
    order_topics_by_prerequisites,
)
from inkmind.intelligence.llm_provider import (
    AnthropicProvider,
    GeminiProvider,
    LLMProvider,
    NullLLMProvider,
    OpenAICompatibleProvider,
    get_llm_provider,
)
from inkmind.intelligence.note_composer import compose_notes
from inkmind.intelligence.quality import review_pages_with_vision, validate_notebook
from inkmind.intelligence.visual_planner import (
    classify_visual_need,
    create_visual_plan_for_notebook,
    plan_concept_visual,
)

__all__ = [
    "AnthropicProvider",
    "GeminiProvider",
    "LLMProvider",
    "NullLLMProvider",
    "OpenAICompatibleProvider",
    "analyse_content",
    "build_chapter_outline_summary",
    "build_concept_hierarchy",
    "classify_visual_need",
    "compose_notes",
    "create_visual_plan_for_notebook",
    "extract_relationships_from_text",
    "get_llm_provider",
    "order_topics_by_prerequisites",
    "plan_concept_visual",
    "review_pages_with_vision",
    "suggest_analogy",
    "validate_notebook",
]
