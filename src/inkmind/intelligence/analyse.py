"""Stage 1 Pedagogical Content Analyzer.

Works deterministically offline with zero LLM API keys, and optionally leverages
an explicit `LLMProvider` when configured.
"""

from __future__ import annotations

import logging
import re

from inkmind.exceptions import ContentAnalysisError
from inkmind.extraction.base import chunk_document
from inkmind.intelligence.concept_mapper import extract_relationships_from_text
from inkmind.intelligence.llm_provider import LLMProvider, NullLLMProvider
from inkmind.schemas.concept import EpistemicTag, Example, ExampleKind, Formula, SourceReference
from inkmind.schemas.diagram import DiagramType
from inkmind.schemas.notebook import (
    ContentAnalysis,
    DiagramSuggestion,
    ExtractedDocument,
    LearnerLevel,
    NoteMode,
    TopicNode,
)

logger = logging.getLogger("inkmind.intelligence.analyse")

_DOMAIN_KEYWORDS: dict[str, tuple[str, ...]] = {
    "Machine Learning": (
        "gradient", "loss", "neural", "optimizer", "sgd", "adam", "derivative", "backprop",
        "epoch", "learning rate", "model", "parameter", "regression", "classification",
    ),
    "Electrical Engineering": (
        "transformer", "winding", "flux", "voltage", "current", "impedance", "induction",
        "faraday", "turns ratio", "circuit", "magnetic", "ac ", "power",
    ),
    "Finance & Venture Capital": (
        "valuation", "pre-money", "post-money", "equity", "dilution", "cap table", "shares",
        "investor", "founder", "cash flow", "npv", "irr", "revenue",
    ),
    "Computer Science": (
        "algorithm", "complexity", "tree", "graph", "database", "latency", "api", "protocol",
        "compiler", "concurrency", "cache", "architecture",
    ),
    "Mathematics": (
        "theorem", "lemma", "proof", "matrix", "eigenvalue", "integral", "derivative",
        "probability", "distribution", "vector",
    ),
}

_DEF_PATTERN = re.compile(
    r"(?:^|\n)\s*(?:\*\*?)?([A-Z][A-Za-z0-9\s/-]{2,48}?)(?:\*\*?)?\s*(?:is defined as|refers to|means|:)\s+([^\n]{15,240})",
    re.MULTILINE,
)
_DISPLAY_MATH_RE = re.compile(r"\$\$(.+?)\$\$", re.DOTALL)
_INLINE_EQ_RE = re.compile(
    r"(?:^|\n)\s*([A-Za-z_\\][A-Za-z0-9_{}\\()/*+\-^\s]{1,35}\s*=\s*[^\n]{2,80})",
    re.MULTILINE,
)
_EXAMPLE_RE = re.compile(
    r"(?:Example(?:\s+\d+)?|For example|Worked Example|Suppose)[:\s-]+([^\n]{15,260})",
    re.IGNORECASE,
)


def _infer_subject(text: str, explicit_subject: str | None) -> str:
    if explicit_subject and explicit_subject.strip():
        return explicit_subject.strip()
    lower = text.lower()
    best_subject = "General Study Notes"
    best_hits = 0
    for subject, kws in _DOMAIN_KEYWORDS.items():
        hits = sum(1 for kw in kws if kw in lower)
        if hits > best_hits:
            best_hits = hits
            best_subject = subject
    return best_subject


def _infer_learner_level(text: str, explicit_level: LearnerLevel | None) -> LearnerLevel:
    if explicit_level is not None:
        return explicit_level
    lower = text.lower()
    if any(w in lower for w in ("theorem", "proof", "hessian", "jacobian", "asymptotic", "edge case", "derivation")):
        return LearnerLevel.ADVANCED
    if any(w in lower for w in ("exam", "cheat sheet", "quick recap", "formula sheet", "flashcard")):
        return LearnerLevel.EXAM_REVISION
    if any(w in lower for w in ("introduction", "for beginners", "intuitively", "no prior", "step by step")):
        return LearnerLevel.BEGINNER
    return LearnerLevel.INTERMEDIATE


def _extract_formulas(text: str, source_name: str) -> list[Formula]:
    formulas: list[Formula] = []
    seen: set[str] = set()

    for match in _DISPLAY_MATH_RE.finditer(text):
        expr = match.group(1).strip()
        if expr and expr not in seen:
            seen.add(expr)
            formulas.append(
                Formula(
                    latex=expr,
                    plain_text=expr,
                    source_references=[SourceReference(source_name=source_name)],
                )
            )

    for match in _INLINE_EQ_RE.finditer(text):
        eq = match.group(1).strip()
        # Filter out assignment lines in prose URLs or YAML-like metadata
        if "http" in eq or len(eq) > 90 or eq.count("=") > 2:
            continue
        if eq not in seen:
            seen.add(eq)
            formulas.append(
                Formula(
                    latex=eq,
                    plain_text=eq,
                    source_references=[SourceReference(source_name=source_name)],
                )
            )
    return formulas[:12]


def _extract_definitions(text: str) -> dict[str, str]:
    defs: dict[str, str] = {}
    for match in _DEF_PATTERN.finditer(text):
        term = re.sub(r"\s+", " ", match.group(1)).strip(" *#-")
        body = re.sub(r"\s+", " ", match.group(2)).strip()
        if 2 <= len(term) <= 50 and len(body) >= 12:
            if term.lower() in {"note", "example", "warning", "tip", "summary", "chapter"}:
                continue
            defs.setdefault(term, body)
    return dict(list(defs.items())[:20])


def _extract_examples(text: str, source_name: str) -> list[Example]:
    examples: list[Example] = []
    for idx, match in enumerate(_EXAMPLE_RE.finditer(text), start=1):
        desc = re.sub(r"\s+", " ", match.group(1)).strip()
        if desc:
            kind = ExampleKind.NUMERICAL if any(ch.isdigit() for ch in desc) else ExampleKind.SCENARIO
            examples.append(
                Example(
                    title=f"Source Example {idx}",
                    kind=kind,
                    description=desc,
                    source_references=[SourceReference(source_name=source_name)],
                )
            )
    return examples[:8]


def _suggest_diagrams(
    topics: list[TopicNode],
    formulas: list[Formula],
    full_text: str,
) -> list[DiagramSuggestion]:
    suggestions: list[DiagramSuggestion] = []
    lower = full_text.lower()

    if len(topics) >= 2:
        suggestions.append(
            DiagramSuggestion(
                concept=topics[0].name,
                diagram_type=DiagramType.CONCEPT_MAP,
                rationale="Shows how core topics and prerequisite ideas connect across the material.",
                suggested_labels=[t.name for t in topics[:6]],
            )
        )

    if any(w in lower for w in ("step", "phase", "iterate", "repeat", "algorithm", "workflow", "process", "loop")):
        suggestions.append(
            DiagramSuggestion(
                concept=f"{topics[0].name} Process" if topics else "Core Process",
                diagram_type=DiagramType.FLOWCHART,
                rationale="Clarifies sequential execution steps and feedback/decision loops.",
                suggested_labels=["Input", "Compute / Evaluate", "Update State", "Check Stopping Condition"],
            )
        )

    if any(w in lower for w in ("versus", "vs", "compared", "difference", "trade-off", "contrast")):
        suggestions.append(
            DiagramSuggestion(
                concept="Method Comparison",
                diagram_type=DiagramType.COMPARISON,
                rationale="Side-by-side comparison highlights key structural differences.",
            )
        )

    if formulas:
        suggestions.append(
            DiagramSuggestion(
                concept=formulas[0].name or "Mathematical Relationship",
                diagram_type=DiagramType.MATH_ILLUSTRATION,
                rationale="Visualizes how variables in the primary equation respond to changes.",
            )
        )

    return suggestions[:4]


def analyse_content(
    source_content: ExtractedDocument | list[ExtractedDocument] | str,
    *,
    learner_level: LearnerLevel | None = None,
    subject: str | None = None,
    depth_preference: NoteMode | None = None,
    llm_provider: LLMProvider | None = None,
) -> ContentAnalysis:
    """Analyze extracted document(s) or topic text into a pedagogical `ContentAnalysis`.

    Supports chunked inspection for large documents and optional LLM refinement when
    an explicit `LLMProvider` is passed.
    """
    if isinstance(source_content, str):
        if not source_content.strip():
            raise ContentAnalysisError("Cannot analyse empty text content.")
        docs = [
            ExtractedDocument(
                source_id="topic_1",
                source_name="direct_input",
                source_type="topic",
                title=source_content.strip().splitlines()[0][:80],
                full_text=source_content.strip(),
            )
        ]
    elif isinstance(source_content, ExtractedDocument):
        docs = [source_content]
    elif isinstance(source_content, list) and all(isinstance(d, ExtractedDocument) for d in source_content):
        if not source_content:
            raise ContentAnalysisError("At least one ExtractedDocument is required.")
        docs = source_content
    else:
        raise ContentAnalysisError("Unsupported `source_content` type for analyse_content.")

    combined_text = "\n\n".join(d.full_text for d in docs if d.full_text).strip()
    if not combined_text and all(not d.headings for d in docs):
        raise ContentAnalysisError("Extracted document(s) contain no analyzable text or headings.")

    inferred_subject = _infer_subject(combined_text, subject)
    inferred_level = _infer_learner_level(combined_text, learner_level)

    # Optional LLM-assisted analysis when caller explicitly configures a live provider
    if llm_provider is not None and not isinstance(llm_provider, NullLLMProvider) and llm_provider.is_configured:
        try:
            prompt_chunks = []
            for d in docs:
                for chunk in chunk_document(d, max_words_per_chunk=1200) or [d.segments]:
                    text_block = "\n".join(s.text for s in chunk) if chunk else d.full_text[:3000]
                    prompt_chunks.append(f"[{d.source_name}]\n{text_block}")
            joined = "\n\n---\n\n".join(prompt_chunks[:4])
            sys_prompt = (
                "You are an expert educational curriculum designer. Analyze the source text, "
                "identify main topics, prerequisites, exact formulas, definitions, relationships, "
                "purposeful diagram suggestions, and any missing context or uncertainties. "
                "Do not invent facts not present in the source."
            )
            user_prompt = (
                f"Target subject: {inferred_subject}\n"
                f"Target learner level: {inferred_level.value}\n"
                f"Preferred note mode: {(depth_preference or NoteMode.COMPREHENSIVE).value}\n\n"
                f"Source Material:\n{joined}"
            )
            return llm_provider.generate_json(sys_prompt, user_prompt, ContentAnalysis)
        except Exception as exc:
            logger.warning("Optional LLM analysis failed (%s); falling back to deterministic analysis.", exc)

    # Deterministic hierarchical analysis across chunked documents
    topics: list[TopicNode] = []
    subtopics: list[str] = []
    source_refs: list[SourceReference] = []
    all_definitions: dict[str, str] = {}
    all_formulas: list[Formula] = []
    all_examples: list[Example] = []
    uncertainties: list[str] = []
    explicit_claims: list[str] = []

    for doc in docs:
        for w in doc.warnings:
            uncertainties.append(f"[{doc.source_name}] {w}")

        if doc.segments:
            chunks = chunk_document(doc, max_words_per_chunk=1200)
            for chunk in chunks:
                for seg in chunk:
                    ref = SourceReference(
                        source_id=doc.source_id,
                        source_name=doc.source_name,
                        page_or_slide=seg.index,
                        section=seg.heading,
                    )
                    source_refs.append(ref)

                    topic_name = seg.heading or (doc.title if seg.index == 1 else f"{doc.source_name} ({seg.label} {seg.index})")
                    if topic_name:
                        clean_name = re.sub(r"^#+\s*", "", topic_name).strip()
                        key_terms = list(
                            dict.fromkeys(
                                re.findall(r"\b[A-Z][a-z]{2,}(?:\s+[A-Z][a-z]{2,})?\b", seg.text)
                            )
                        )[:8]
                        first_sentence = re.split(r"(?<=[.!?])\s+", seg.text.strip())[0][:220] if seg.text else ""
                        # Merge if same heading already created
                        existing = next((t for t in topics if t.name.lower() == clean_name.lower()), None)
                        if existing:
                            for kt in key_terms:
                                if kt not in existing.key_terms:
                                    existing.key_terms.append(kt)
                            existing.source_references.append(ref)
                        else:
                            topics.append(
                                TopicNode(
                                    name=clean_name,
                                    subtopics=[h for h in seg.headings[1:5] if h != clean_name],
                                    key_terms=key_terms,
                                    summary=first_sentence,
                                    source_references=[ref],
                                )
                            )
                        for sub in seg.headings[1:5]:
                            if sub not in subtopics and sub != clean_name:
                                subtopics.append(sub)

                    for k, v in _extract_definitions(seg.text).items():
                        all_definitions.setdefault(k, v)
                    all_formulas.extend(_extract_formulas(seg.text, doc.source_name))
                    all_examples.extend(_extract_examples(seg.text, doc.source_name))
        else:
            ref = SourceReference(source_id=doc.source_id, source_name=doc.source_name)
            source_refs.append(ref)
            topics.append(
                TopicNode(
                    name=doc.title or doc.source_name,
                    summary=combined_text[:200],
                    source_references=[ref],
                )
            )
            all_definitions.update(_extract_definitions(doc.full_text))
            all_formulas.extend(_extract_formulas(doc.full_text, doc.source_name))
            all_examples.extend(_extract_examples(doc.full_text, doc.source_name))

    # Deduplicate formulas
    unique_formulas: list[Formula] = []
    seen_latex: set[str] = set()
    for f in all_formulas:
        if f.latex not in seen_latex:
            seen_latex.add(f.latex)
            unique_formulas.append(f)

    topic_names = [t.name for t in topics]
    relationships = extract_relationships_from_text(combined_text, topic_names)
    prerequisites = list(
        dict.fromkeys(
            r.target
            for r in relationships
            if r.relationship in {"prerequisite", "depends_on"}
        )
    )

    if not unique_formulas and any(w in combined_text.lower() for w in ("equation", "formula", "calculate", "derivative")):
        uncertainties.append(
            "Source text mentions mathematical equations or calculations, but explicit LaTeX expressions were sparse or image-embedded."
        )

    if not topics:
        topics.append(TopicNode(name=inferred_subject, summary=combined_text[:200]))

    for t in topics[:10]:
        explicit_claims.append(f"Topic '{t.name}' identified directly in source headings/segments.")

    learning_objectives = [
        f"Understand the core mechanism and definition of {t.name}." for t in topics[:5]
    ]
    if relationships:
        learning_objectives.append(
            f"Connect how {relationships[0].source or topics[0].name} interacts with {relationships[0].target}."
        )

    suggestions = _suggest_diagrams(topics, unique_formulas, combined_text)

    return ContentAnalysis(
        subject=inferred_subject,
        inferred_level=inferred_level,
        learning_objectives=learning_objectives,
        main_topics=topics,
        subtopics=subtopics,
        prerequisites=prerequisites,
        concept_dependencies=[r for r in relationships if r.relationship in {"prerequisite", "depends_on", "enables"}],
        important_definitions=all_definitions,
        formulas=unique_formulas,
        examples=all_examples[:8],
        relationships=relationships,
        suggested_diagrams=suggestions,
        missing_context_and_uncertainties=uncertainties,
        epistemic_notes={
            EpistemicTag.SOURCE_EXPLICIT: explicit_claims,
            EpistemicTag.UNCERTAIN: uncertainties,
        },
        source_references=source_refs,
    )
