"""Concept hierarchy, prerequisite ordering, and semantic relationship mapping."""

from __future__ import annotations

import re
from collections import defaultdict, deque

from inkmind.schemas.concept import ConceptRelationship, RelationshipType
from inkmind.schemas.notebook import Chapter, ContentAnalysis, TopicNode

_RELATION_PATTERNS: list[tuple[re.Pattern[str], RelationshipType, str]] = [
    (
        re.compile(r"\b([A-Z][A-Za-z0-9\s-]{2,40}?)\s+(?:depends on|requires|builds upon)\s+([A-Z]?[A-Za-z0-9\s-]{2,40}?)[.,;]", re.IGNORECASE),
        RelationshipType.PREREQUISITE,
        "Foundational prerequisite relationship stated in source.",
    ),
    (
        re.compile(r"\b([A-Z][A-Za-z0-9\s-]{2,40}?)\s+(?:controls|regulates|scales|determines)\s+([A-Z]?[A-Za-z0-9\s-]{2,40}?)[.,;]", re.IGNORECASE),
        RelationshipType.CONTROLS,
        "Direct control or parameter influence described in source.",
    ),
    (
        re.compile(r"\b([A-Z][A-Za-z0-9\s-]{2,40}?)\s+(?:causes|induces|produces|leads to)\s+([A-Z]?[A-Za-z0-9\s-]{2,40}?)[.,;]", re.IGNORECASE),
        RelationshipType.CAUSES,
        "Cause-and-effect mechanism identified in source.",
    ),
    (
        re.compile(r"\b([A-Z][A-Za-z0-9\s-]{2,40}?)\s+(?:versus|vs\.?|compared with|contrasts with)\s+([A-Z]?[A-Za-z0-9\s-]{2,40}?)[.,;]", re.IGNORECASE),
        RelationshipType.CONTRASTS_WITH,
        "Comparison/contrast highlighted for conceptual distinction.",
    ),
]


def _clean_phrase(raw: str) -> str:
    cleaned = re.sub(r"\s+", " ", raw).strip(" .,:;\"'()")
    words = cleaned.split()
    if len(words) > 5:
        cleaned = " ".join(words[:5])
    return cleaned


def extract_relationships_from_text(
    text: str,
    known_topics: list[str] | None = None,
) -> list[ConceptRelationship]:
    """Discover grounded semantic relationships between concepts without inventing artificial links."""
    relationships: list[ConceptRelationship] = []
    seen: set[tuple[str, str, str]] = set()
    known_lower = {t.lower(): t for t in (known_topics or [])}

    for pattern, rel_type, default_expl in _RELATION_PATTERNS:
        for match in pattern.finditer(text):
            src = _clean_phrase(match.group(1))
            tgt = _clean_phrase(match.group(2))
            if not src or not tgt or src.lower() == tgt.lower():
                continue
            if len(src) < 3 or len(tgt) < 3:
                continue
            src = known_lower.get(src.lower(), src)
            tgt = known_lower.get(tgt.lower(), tgt)
            key = (src.lower(), tgt.lower(), rel_type.value)
            if key not in seen:
                seen.add(key)
                relationships.append(
                    ConceptRelationship(
                        source=src,
                        target=tgt,
                        relationship=rel_type.value,
                        explanation=f"{src} {rel_type.value.replace('_', ' ')} {tgt}: {default_expl}",
                        bidirectional=(rel_type == RelationshipType.CONTRASTS_WITH),
                    )
                )

    # Sequential topic progression where adjacent headings explicitly share key terms
    if known_topics and len(known_topics) >= 2:
        for idx in range(len(known_topics) - 1):
            a = known_topics[idx]
            b = known_topics[idx + 1]
            a_tokens = {w.lower() for w in re.findall(r"[A-Za-z]{4,}", a)}
            b_tokens = {w.lower() for w in re.findall(r"[A-Za-z]{4,}", b)}
            shared = a_tokens & b_tokens
            if shared:
                key = (a.lower(), b.lower(), RelationshipType.ENABLES.value)
                if key not in seen:
                    seen.add(key)
                    relationships.append(
                        ConceptRelationship(
                            source=a,
                            target=b,
                            relationship=RelationshipType.ENABLES.value,
                            explanation=f"Understanding '{a}' lays groundwork for '{b}' (shared focus: {', '.join(sorted(shared))}).",
                        )
                    )

    return relationships[:24]


def order_topics_by_prerequisites(
    topics: list[TopicNode],
    relationships: list[ConceptRelationship],
) -> list[TopicNode]:
    """Topologically sort topics so prerequisite concepts precede dependent ones.

    Preserves original document order as tie-breaker and safely breaks cycles.
    """
    if len(topics) <= 1:
        return list(topics)

    name_to_idx = {t.name.lower(): i for i, t in enumerate(topics)}
    adj: dict[int, list[int]] = defaultdict(list)
    indegree = [0] * len(topics)

    for rel in relationships:
        if not rel.source:
            continue
        s_idx = name_to_idx.get(rel.source.lower())
        t_idx = name_to_idx.get(rel.target.lower())
        if s_idx is None or t_idx is None or s_idx == t_idx:
            continue
        if rel.relationship in {
            RelationshipType.PREREQUISITE.value,
            RelationshipType.DEPENDS_ON.value,
        }:
            # source depends on target -> target must come before source
            if s_idx not in adj[t_idx]:
                adj[t_idx].append(s_idx)
                indegree[s_idx] += 1
        elif rel.relationship in {
            RelationshipType.ENABLES.value,
            RelationshipType.CAUSES.value,
        }:
            if t_idx not in adj[s_idx]:
                adj[s_idx].append(t_idx)
                indegree[t_idx] += 1

    queue: deque[int] = deque(i for i, deg in enumerate(indegree) if deg == 0)
    ordered_indices: list[int] = []
    visited: set[int] = set()

    while queue:
        idx = queue.popleft()
        if idx in visited:
            continue
        visited.add(idx)
        ordered_indices.append(idx)
        for nxt in adj[idx]:
            indegree[nxt] -= 1
            if indegree[nxt] <= 0 and nxt not in visited:
                queue.append(nxt)

    # Append any remaining nodes involved in cycles in original order
    for idx in range(len(topics)):
        if idx not in visited:
            ordered_indices.append(idx)

    return [topics[i] for i in ordered_indices]


def build_concept_hierarchy(analysis: ContentAnalysis) -> list[dict[str, object]]:
    """Build a Subject -> Chapter/Topic -> Subtopic -> Concept tree dictionary."""
    ordered = order_topics_by_prerequisites(analysis.main_topics, analysis.concept_dependencies)
    hierarchy: list[dict[str, object]] = []
    for t in ordered:
        hierarchy.append(
            {
                "topic": t.name,
                "subtopics": t.subtopics,
                "key_terms": t.key_terms,
                "related": [
                    {
                        "target": r.target,
                        "relationship": r.relationship,
                        "explanation": r.explanation,
                    }
                    for r in analysis.relationships
                    if r.source and r.source.lower() == t.name.lower()
                ],
            }
        )
    return hierarchy


def build_chapter_outline_summary(chapters: list[Chapter]) -> list[str]:
    """Return a clean sequential outline of chapters -> sections -> concepts."""
    lines: list[str] = []
    for ch in chapters:
        lines.append(f"Chapter: {ch.title}")
        for sec in ch.sections:
            concept_names = ", ".join(c.name for c in sec.concepts)
            lines.append(f"  - {sec.heading}: [{concept_names}]")
    return lines
