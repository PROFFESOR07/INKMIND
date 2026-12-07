"""Stage 3 & 4 Note Composition Engine.

Supports three clean modes:
1. Agent-supplied structured notes (validates, enriches diagrams & formatting).
2. Optional external LLM composition (when an LLMProvider is explicitly configured).
3. Deterministic offline pedagogical composition from ContentAnalysis + ExtractedDocument.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from inkmind.diagrams.dispatcher import generate_diagram_for_spec
from inkmind.intelligence.analogy_engine import suggest_analogy
from inkmind.intelligence.analyse import analyse_content
from inkmind.intelligence.concept_mapper import order_topics_by_prerequisites
from inkmind.intelligence.llm_provider import LLMProvider, NullLLMProvider
from inkmind.intelligence.visual_planner import create_visual_plan_for_notebook
from inkmind.schemas.concept import (
    Concept,
    ConceptRelationship,
    EpistemicTag,
    Example,
    Explanation,
    MemoryAnchors,
    SourceReference,
)
from inkmind.schemas.diagram import Diagram, DiagramEdge, DiagramNode, DiagramType
from inkmind.schemas.notebook import (
    Chapter,
    ContentAnalysis,
    ExtractedDocument,
    LearnerLevel,
    Notebook,
    NoteMode,
    PageLayout,
    Section,
    ThemeName,
)

logger = logging.getLogger("inkmind.intelligence.note_composer")

_FILLER_PREFIXES = (
    "in today's fast-paced world",
    "in today's world",
    "in this comprehensive guide",
    "in conclusion,",
    "to summarize everything we have learned",
    "delve into",
)


def _strip_generic_filler(text: str) -> str:
    cleaned = text.strip()
    lower = cleaned.lower()
    for prefix in _FILLER_PREFIXES:
        if lower.startswith(prefix):
            idx = cleaned.find(".")
            if idx != -1 and idx < len(cleaned) - 10:
                cleaned = cleaned[idx + 1 :].strip()
            break
    return cleaned


def _adapt_explanation_depth(
    topic_name: str,
    raw_summary: str,
    definition: str,
    level: LearnerLevel,
    note_mode: NoteMode,
) -> Explanation:
    """Shape the pedagogical explanation to the target learner level and note mode."""
    base = _strip_generic_filler(raw_summary) or definition
    if level == LearnerLevel.BEGINNER or note_mode == NoteMode.CONCISE:
        return Explanation(
            what_it_is=base,
            why_it_exists=f"Helps build clear intuition for {topic_name} before tackling formal notation.",
            how_it_works=None if note_mode == NoteMode.CONCISE else f"Focus on the core cause-and-effect behind {topic_name}.",
            epistemic_status=EpistemicTag.AI_EXPLANATION,
        )
    if level == LearnerLevel.EXAM_REVISION or note_mode == NoteMode.REVISION:
        return Explanation(
            what_it_is=base,
            when_used=f"Key revision check: verify assumptions and units when applying {topic_name}.",
            epistemic_status=EpistemicTag.AI_EXPLANATION,
        )
    if level == LearnerLevel.ADVANCED:
        return Explanation(
            what_it_is=base,
            why_it_exists=f"Formalizes {topic_name} so edge cases, boundary assumptions, and failure modes stay explicit.",
            how_it_works="Examine how parameter sensitivity and governing equations behave under extreme regimes.",
            when_used=f"Apply {topic_name} when standard simplifying assumptions are verified.",
            epistemic_status=EpistemicTag.AI_EXPLANATION,
        )
    return Explanation(
        what_it_is=base,
        why_it_exists=f"{topic_name} bridges foundational theory with practical problem solving.",
        how_it_works=f"Follow the input-to-outcome mechanism and watch how related concepts constrain {topic_name}.",
        epistemic_status=EpistemicTag.AI_EXPLANATION,
    )


def _ensure_notebook_diagrams(notebook: Notebook) -> Notebook:
    """Render SVG content for any Diagram specifications attached to sections or concepts."""
    theme_str = notebook.theme.value
    for chapter in notebook.chapters:
        for section in chapter.sections:
            for idx, diag in enumerate(section.diagrams):
                if not diag.svg_content:
                    rendered = generate_diagram_for_spec(diag, style=theme_str)
                    section.diagrams[idx] = rendered
            for concept in section.concepts:
                updated_visuals: list[Any] = []
                for vis in concept.visuals:
                    if isinstance(vis, Diagram):
                        updated_visuals.append(
                            vis if vis.svg_content else generate_diagram_for_spec(vis, style=theme_str)
                        )
                    elif isinstance(vis, dict):
                        d_obj = Diagram.model_validate(vis)
                        updated_visuals.append(
                            d_obj if d_obj.svg_content else generate_diagram_for_spec(d_obj, style=theme_str)
                        )
                    else:
                        updated_visuals.append(vis)
                concept.visuals = updated_visuals
    return notebook


def compose_notes(
    source_content: ExtractedDocument | list[ExtractedDocument] | str | None = None,
    *,
    analysis: ContentAnalysis | None = None,
    structured_notes: Notebook | dict[str, Any] | None = None,
    learner_level: LearnerLevel | None = None,
    note_mode: NoteMode = NoteMode.COMPREHENSIVE,
    theme: ThemeName = ThemeName.ACADEMIC_SKETCHBOOK,
    page_layout: PageLayout | None = None,
    instructions: str | None = None,
    title: str | None = None,
    subject: str | None = None,
    llm_provider: LLMProvider | None = None,
    auto_visual_plan: bool = False,
) -> Notebook:
    """Compose a complete, validated `Notebook` from agent-supplied data or extracted sources."""
    # Mode 1: Agent-supplied canonical structured notes (primary MCP Agent-Skill workflow)
    if structured_notes is not None:
        nb = (
            structured_notes
            if isinstance(structured_notes, Notebook)
            else Notebook.model_validate(structured_notes)
        )
        if learner_level is not None:
            nb.learner_level = learner_level
        if theme != ThemeName.ACADEMIC_SKETCHBOOK or nb.theme is None:
            nb.theme = theme
        if page_layout is not None:
            nb.page_layout = page_layout
        if title:
            nb.title = title
        if subject:
            nb.subject = subject
        nb = _ensure_notebook_diagrams(nb)
        if auto_visual_plan:
            nb, _ = create_visual_plan_for_notebook(nb)
        return nb

    if source_content is None and analysis is None:
        raise ValueError("Provide `structured_notes`, `analysis`, or `source_content`.")

    # Gather source documents if available
    docs: list[ExtractedDocument] = []
    if isinstance(source_content, ExtractedDocument):
        docs = [source_content]
    elif isinstance(source_content, list):
        docs = source_content
    elif isinstance(source_content, str):
        docs = [
            ExtractedDocument(
                source_id="topic_1",
                source_name="direct_topic",
                source_type="topic",
                title=title or source_content.strip().splitlines()[0][:80],
                full_text=source_content.strip(),
            )
        ]

    if analysis is None:
        analysis = analyse_content(
            docs if docs else "",
            learner_level=learner_level,
            subject=subject,
            depth_preference=note_mode,
            llm_provider=llm_provider,
        )

    effective_level = learner_level or analysis.inferred_level
    effective_subject = subject or analysis.subject
    effective_title = title or (docs[0].title if docs and docs[0].title else None) or f"{effective_subject} Study Notebook"

    # Mode 2: Optional external LLM generation
    if llm_provider is not None and not isinstance(llm_provider, NullLLMProvider) and llm_provider.is_configured:
        try:
            sys_prompt = (
                "You are an outstanding teacher preparing personal, crystal-clear handwritten study notes. "
                "Follow these principles: teach rather than summarize; include mechanisms, real-world analogies "
                "with limitations, concept relationships, exact formulas, and purposeful diagrams. "
                "Never use generic AI filler introductions or repeat conclusions."
            )
            source_excerpt = "\n\n".join(d.full_text[:2500] for d in docs)
            user_prompt = (
                f"Title: {effective_title}\nSubject: {effective_subject}\n"
                f"Learner Level: {effective_level.value}\nNote Mode: {note_mode.value}\n"
                f"Theme: {theme.value}\n"
                f"Extra Instructions: {instructions or 'None'}\n\n"
                f"Analysis Summary:\n{analysis.model_dump_json(indent=2)}\n\n"
                f"Source Material Excerpt:\n{source_excerpt}"
            )
            nb = llm_provider.generate_json(sys_prompt, user_prompt, Notebook)
            nb.theme = theme
            if page_layout is not None:
                nb.page_layout = page_layout
            return _ensure_notebook_diagrams(nb)
        except Exception as exc:
            logger.warning("Optional LLM note generation failed (%s); using deterministic composer.", exc)

    # Mode 3: Deterministic pedagogical composition from analysis + source segments
    ordered_topics = order_topics_by_prerequisites(analysis.main_topics, analysis.concept_dependencies)
    sections: list[Section] = []

    segment_by_heading: dict[str, str] = {}
    for d in docs:
        for seg in d.segments:
            if seg.heading and seg.text:
                segment_by_heading.setdefault(seg.heading.lower(), seg.text)

    for idx, topic in enumerate(ordered_topics):
        topic_name = topic.name
        raw_text = segment_by_heading.get(topic_name.lower(), topic.summary)
        # Find matching definition
        definition = analysis.important_definitions.get(topic_name)
        if not definition:
            # Try substring match in definitions
            for dk, dv in analysis.important_definitions.items():
                if dk.lower() in topic_name.lower() or topic_name.lower() in dk.lower():
                    definition = dv
                    break
        if not definition:
            sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", raw_text) if len(s.strip()) > 15]
            definition = sentences[0] if sentences else f"Core concept covering {topic_name} in {effective_subject}."

        explanation = _adapt_explanation_depth(topic_name, raw_text, definition, effective_level, note_mode)

        # Attach matching formulas
        topic_formulas = [
            f
            for f in analysis.formulas
            if (f.name and f.name.lower() in topic_name.lower())
            or any(term.lower() in f.latex.lower() for term in topic.key_terms[:3] if len(term) > 2)
        ]
        if idx == 0 and not topic_formulas and analysis.formulas:
            topic_formulas = analysis.formulas[:2]

        # Attach matching examples
        topic_examples: list[Example] = [
            ex for ex in analysis.examples if topic_name.lower().split()[0] in ex.description.lower()
        ]
        if idx == 0 and not topic_examples and analysis.examples:
            topic_examples = analysis.examples[:1]

        # Attach matching relationships
        topic_rels: list[ConceptRelationship] = [
            r
            for r in analysis.relationships
            if (r.source and r.source.lower() == topic_name.lower())
            or r.target.lower() == topic_name.lower()
        ]

        # Mechanism-matched analogy (only when authentic, omitted in pure exam revision)
        analogy = None
        if effective_level != LearnerLevel.EXAM_REVISION:
            analogy = suggest_analogy(topic_name, raw_text)

        # Concise key takeaway (unique per concept, never generic boilerplate)
        takeaway = (
            f"Remember how {topic_name} links to {topic_rels[0].target}."
            if topic_rels
            else f"Anchor point: {definition[:110].rstrip('.')}."
        )

        concept = Concept(
            name=topic_name,
            definition=definition,
            explanation=explanation,
            why_it_matters=f"Essential building block for mastering {effective_subject}.",
            prerequisites=[
                r.target for r in topic_rels if r.relationship in {"prerequisite", "depends_on"}
            ],
            analogy=analogy,
            examples=topic_examples,
            relationships=topic_rels,
            formulas=topic_formulas,
            memory_anchors=MemoryAnchors(key_takeaways=[takeaway]),
            key_takeaway=takeaway,
            margin_note=f"Check: {topic.key_terms[0]}" if topic.key_terms else None,
            epistemic_status=EpistemicTag.SOURCE_EXPLICIT if topic.source_references else EpistemicTag.AI_EXPLANATION,
            source_references=topic.source_references,
        )

        section_diagrams: list[Diagram] = []
        if idx == 0 and len(ordered_topics) >= 2:
            nodes = [
                DiagramNode(
                    id=f"t{i+1}",
                    label=t.name[:34],
                    role="primary" if i == 0 else "default",
                )
                for i, t in enumerate(ordered_topics[:6])
            ]
            edges = [
                DiagramEdge(
                    source=f"t{i+1}",
                    target=f"t{i+2}",
                    label="leads to",
                )
                for i in range(len(nodes) - 1)
            ]
            # Also honor explicit relationship edges where node labels match
            label_to_id = {n.label.lower(): n.id for n in nodes}
            for rel in analysis.relationships:
                if rel.source and rel.source.lower() in label_to_id and rel.target.lower() in label_to_id:
                    s_id = label_to_id[rel.source.lower()]
                    t_id = label_to_id[rel.target.lower()]
                    if s_id != t_id:
                        edges.append(DiagramEdge(source=s_id, target=t_id, label=rel.relationship.replace("_", " ")))

            diag_type = (
                DiagramType.MIND_MAP
                if theme == ThemeName.VISUAL_MIND_MAP or note_mode == NoteMode.VISUAL_MAP
                else DiagramType.CONCEPT_MAP
            )
            section_diagrams.append(
                Diagram(
                    id="overview_concept_map",
                    title=f"{effective_subject}: Concept Map",
                    diagram_type=diag_type,
                    concept=effective_subject,
                    caption="Concept progression and structural links across this notebook.",
                    nodes=nodes,
                    edges=edges,
                )
            )

        sections.append(
            Section(
                heading=topic_name,
                learning_objective=f"Explain {topic_name} clearly and connect it to neighboring ideas.",
                concepts=[concept],
                diagrams=section_diagrams,
                sticky_notes=[f"Focus: {', '.join(topic.key_terms[:3])}"] if topic.key_terms else [],
                source_references=topic.source_references,
            )
        )

    chapter = Chapter(
        title=effective_title,
        subtitle=f"{effective_subject} • {effective_level.value.replace('_', ' ').title()} Level",
        overview=(
            f"Structured study progression covering {len(sections)} core topic(s)."
            + (f" Custom guidance: {instructions}" if instructions else "")
        ),
        prerequisites=analysis.prerequisites,
        sections=sections,
        source_references=analysis.source_references[:8],
    )

    notebook = Notebook(
        title=effective_title,
        subject=effective_subject,
        learner_level=effective_level,
        note_mode=note_mode,
        theme=theme,
        page_layout=page_layout or PageLayout(),
        learning_objectives=analysis.learning_objectives,
        prerequisites=analysis.prerequisites,
        chapters=[chapter],
        glossary=analysis.important_definitions,
        sources=[
            SourceReference(
                source_id=d.source_id,
                source_name=d.source_name,
                section=d.title,
            )
            for d in docs
        ],
        uncertainties=analysis.missing_context_and_uncertainties,
        metadata={
            "composition_mode": "deterministic_offline",
            "instructions": instructions or "",
        },
    )

    nb_done = _ensure_notebook_diagrams(notebook)
    if auto_visual_plan:
        nb_done, _ = create_visual_plan_for_notebook(nb_done)
    return nb_done
