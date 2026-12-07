"""Intelligent Visual Planner classifying concept illustration needs (Essential -> None)."""

from __future__ import annotations

from inkmind.imaging.prompt_builder import build_concept_image_prompt, resolve_illustration_style
from inkmind.schemas.concept import Concept
from inkmind.schemas.notebook import Notebook, ThemeName
from inkmind.schemas.visual import (
    ContentDensity,
    IllustrationPriority,
    VisualPlacement,
    VisualPlan,
    VisualType,
)

_ESSENTIAL_KEYWORDS = (
    "gradient descent", "loss landscape", "neural network", "backprop", "decision boundary",
    "overfitting", "transformer", "winding", "magnetic", "induction", "circuit", "motor",
    "power system", "cell", "anatomy", "organ", "mitochondria", "enzyme", "dilution",
    "valuation", "cap table", "cash flow", "geometry", "vector", "architecture", "landscape",
)

_HELPFUL_KEYWORDS = (
    "process", "workflow", "pipeline", "cycle", "growth", "comparison", "trade-off",
    "momentum", "adam", "sgd", "turns ratio", "market", "mechanism", "learning rate",
)

_NO_VISUAL_KEYWORDS = (
    "notation", "glossary", "terminology", "acronym", "convention", "definition only",
)


def classify_visual_need(concept: Concept, *, subject: str = "") -> tuple[IllustrationPriority, str]:
    """Determine whether an illustration adds genuine comprehension value for `concept`."""
    haystack = f"{subject} {concept.name} {concept.definition} {concept.explanation_text()}".lower()

    if any(k in haystack for k in _NO_VISUAL_KEYWORDS) and not concept.examples:
        return IllustrationPriority.NONE, "Concise prose/formula is sufficient; illustration would be decorative."

    if any(k in haystack for k in _ESSENTIAL_KEYWORDS):
        return (
            IllustrationPriority.ESSENTIAL,
            f"Spatial/structural illustration materially clarifies the mechanism of {concept.name}.",
        )

    if any(k in haystack for k in _HELPFUL_KEYWORDS) or len(concept.relationships) >= 2:
        return (
            IllustrationPriority.HELPFUL,
            f"Visual scene reinforces relationships and dynamics in {concept.name}.",
        )

    if len(concept.formulas) >= 1 and not concept.analogy:
        return (
            IllustrationPriority.NONE,
            "Formula block and variable legend already provide clear representation.",
        )

    if concept.analogy is not None:
        return (
            IllustrationPriority.OPTIONAL,
            "Analogy conveys intuition; a compact visual can reinforce it if space permits.",
        )

    return IllustrationPriority.NONE, "Prose explanation is clear without adding decorative imagery."


def _derive_visual_subject(concept: Concept) -> str:
    name_l = concept.name.lower()
    if "gradient descent" in name_l:
        return "A ball rolling step-by-step down a curved valley loss landscape toward a minimum"
    if "learning rate" in name_l or "minima" in name_l:
        return "Side-by-side curved loss valleys comparing tiny, ideal, and overshooting descent steps"
    if "transformer" in name_l or "induction" in name_l:
        return "Cutaway transformer iron core with primary coil, alternating magnetic flux lines, and secondary coil"
    if "turns ratio" in name_l:
        return "Step-down transformer coil turn ratio linking high-voltage primary to low-voltage secondary load"
    if "neural" in name_l or "backprop" in name_l:
        return "Hand-sketched multi-layer neural network showing forward activation and backward error flow"
    if "dilution" in name_l or "valuation" in name_l:
        return "Pre-money equity pie expanding into a larger post-money pie after new investment cash arrives"
    if concept.analogy:
        return f"{concept.analogy.scenario} illustrating {concept.name}"
    return f"Conceptual mechanism diagram of {concept.name}"


def plan_concept_visual(
    concept: Concept,
    *,
    theme: ThemeName = ThemeName.ACADEMIC_SKETCHBOOK,
    density: ContentDensity = ContentDensity.COMPACT,
    subject_domain: str = "",
    force_plan: bool = False,
) -> VisualPlan:
    """Create or enrich a concept's `VisualPlan` and structured `ImagePrompt`."""
    if concept.visual_plan is not None:
        plan = concept.visual_plan.model_copy(deep=True)
        if plan.visual_type == VisualType.GENERATED_ILLUSTRATION and plan.image_prompt is None:
            plan.image_prompt = build_concept_image_prompt(
                concept, plan, theme=theme, subject_domain=subject_domain
            )
        return plan

    priority, rationale = classify_visual_need(concept, subject=subject_domain)
    if force_plan and priority == IllustrationPriority.NONE:
        priority = IllustrationPriority.HELPFUL

    if priority == IllustrationPriority.NONE:
        return VisualPlan(
            priority=IllustrationPriority.NONE,
            visual_type=VisualType.NONE,
            subject=concept.name,
            rationale=rationale,
        )

    # Extract concise separate labels (never embedded long text!)
    labels: list[str] = []
    for f in concept.formulas[:1]:
        labels.extend(list(f.variables.keys())[:3])
    if not labels:
        labels = [r.target for r in concept.relationships[:3]] or [concept.name]

    annotations: list[str] = []
    if concept.key_takeaway:
        annotations.append(concept.key_takeaway[:78])
    elif concept.margin_note:
        annotations.append(concept.margin_note[:78])

    placement = (
        VisualPlacement.BESIDE_EXPLANATION
        if density == ContentDensity.COMPACT
        else (
            VisualPlacement.BELOW_EXPLANATION
            if priority == IllustrationPriority.ESSENTIAL
            else VisualPlacement.BESIDE_EXPLANATION
        )
    )
    aspect_ratio = "4:3" if placement == VisualPlacement.BESIDE_EXPLANATION else "16:9"
    style = resolve_illustration_style(theme)
    subj = _derive_visual_subject(concept)

    plan = VisualPlan(
        priority=priority,
        visual_type=VisualType.GENERATED_ILLUSTRATION,
        subject=subj,
        style=style,
        aspect_ratio=aspect_ratio,
        labels=labels[:4],
        annotations=annotations[:2],
        placement=placement,
        rationale=rationale,
    )
    plan.image_prompt = build_concept_image_prompt(
        concept, plan, theme=theme, subject_domain=subject_domain
    )
    return plan


def create_visual_plan_for_notebook(
    notebook: Notebook,
    *,
    include_optional: bool = False,
) -> tuple[Notebook, list[dict[str, object]]]:
    """Attach `VisualPlan`s to concepts across `notebook` and return a structured summary."""
    updated = notebook.model_copy(deep=True)
    summary: list[dict[str, object]] = []

    for ch in updated.chapters:
        for sec in ch.sections:
            for concept in sec.concepts:
                plan = plan_concept_visual(
                    concept,
                    theme=updated.theme,
                    density=updated.content_density,
                    subject_domain=updated.subject,
                )
                if plan.priority == IllustrationPriority.OPTIONAL and not include_optional:
                    plan = VisualPlan(
                        priority=IllustrationPriority.OPTIONAL,
                        visual_type=VisualType.NONE,
                        subject=plan.subject,
                        rationale="Classified optional; skipped to prevent page overcrowding.",
                    )
                concept.visual_plan = plan
                summary.append(
                    {
                        "concept_id": concept.id,
                        "concept_name": concept.name,
                        "priority": plan.priority.value,
                        "visual_type": plan.visual_type.value,
                        "placement": plan.placement.value,
                        "subject": plan.subject,
                        "labels": plan.labels,
                        "compiled_prompt": plan.image_prompt.to_provider_prompt() if plan.image_prompt else None,
                        "rationale": plan.rationale,
                    }
                )
    return updated, summary
