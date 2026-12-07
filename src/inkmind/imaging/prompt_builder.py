"""Concept-specific structured ImagePrompt builder (never generic prompts)."""

from __future__ import annotations

from inkmind.schemas.concept import Concept
from inkmind.schemas.notebook import ThemeName
from inkmind.schemas.visual import (
    IllustrationStyle,
    ImagePrompt,
    VisualPlacement,
    VisualPlan,
)

_THEME_ILLUSTRATION_STYLE: dict[ThemeName, str] = {
    ThemeName.ACADEMIC_SKETCHBOOK: IllustrationStyle.PENCIL_SKETCH.value,
    ThemeName.MINIMAL_NOTEBOOK: IllustrationStyle.PENCIL_SKETCH.value,
    ThemeName.COLOURFUL_WHITEBOARD: IllustrationStyle.MARKER_DIAGRAM.value,
    ThemeName.WHITEBOARD_CLASSROOM: IllustrationStyle.MARKER_DIAGRAM.value,
    ThemeName.ENGINEERING_JOURNAL: IllustrationStyle.TECHNICAL_CROSS_SECTION.value,
    ThemeName.ENGINEERING_NOTES: IllustrationStyle.TECHNICAL_CROSS_SECTION.value,
    ThemeName.ILLUSTRATED_SCIENCE_NOTEBOOK: IllustrationStyle.COLORED_PENCIL.value,
    ThemeName.VISUAL_MIND_MAP: IllustrationStyle.INK_AND_WASH.value,
    ThemeName.PERSONAL_STUDY_JOURNAL: IllustrationStyle.INK_AND_WASH.value,
}


def resolve_illustration_style(theme: ThemeName, override_style: str | None = None) -> str:
    if override_style and override_style.strip():
        return override_style.strip()
    return _THEME_ILLUSTRATION_STYLE.get(theme, IllustrationStyle.HAND_DRAWN_SCIENTIFIC.value)


def build_concept_image_prompt(
    concept: Concept,
    visual_plan: VisualPlan,
    *,
    theme: ThemeName = ThemeName.ACADEMIC_SKETCHBOOK,
    subject_domain: str = "",
) -> ImagePrompt:
    """Construct a detailed, concept-specific `ImagePrompt` from pedagogical context."""
    if visual_plan.image_prompt is not None:
        return visual_plan.image_prompt

    style = resolve_illustration_style(theme, visual_plan.style)
    haystack = f"{subject_domain} {concept.name} {visual_plan.subject} {concept.definition}".lower()

    elements: list[str] = []
    relationships: list[str] = []
    view_angle = "clear slightly elevated oblique educational diagram perspective"

    if any(k in haystack for k in ("gradient descent", "loss landscape", "minima", "slope")):
        elements = [
            "a smooth curved 3D/2D valley loss surface drawn in fine ink and pencil shading",
            "a small shaded sphere perched high on the slope",
            "dotted stepping trajectory showing 4-5 decreasing steps toward the valley floor",
            "a highlighted basin marking the minimum point",
        ]
        relationships = [
            "each step arrow points downhill strictly opposite the upward slope",
            "step spacing narrows slightly as the curve flattens near the minimum",
        ]
        view_angle = "three-quarter side cross-section of the curved valley"
    elif any(k in haystack for k in ("transformer", "winding", "magnetic flux", "induction")):
        elements = [
            "a laminated rectangular ferromagnetic core cross-section",
            "copper-colored primary coil turns wrapped around the left limb",
            "secondary coil turns wrapped around the right limb",
            "curved dashed magnetic flux lines looping through the core",
        ]
        relationships = [
            "primary alternating source drives magnetic flux loops that thread through secondary windings",
            "visual contrast between left and right winding turn density",
        ]
        view_angle = "clean cutaway front cross-section"
    elif any(k in haystack for k in ("neural network", "perceptron", "layer", "backprop")):
        elements = [
            "three cleanly aligned columns of hand-drawn circular nodes (input, hidden, output layers)",
            "fine pen connecting lines linking nodes across layers",
            "subtle directional flow strokes from input toward output",
        ]
        relationships = [
            "left-to-right signal propagation across weighted connections",
        ]
        view_angle = "flat orthographic schematic view"
    elif any(k in haystack for k in ("valuation", "dilution", "equity", "cap table", "pizza")):
        elements = [
            "two side-by-side hand-sketched segmented ownership circles showing a smaller pre-money pie expanding into a larger post-money pie",
            "distinct subtle colored pencil shading separating founder slice and incoming investor slice",
        ]
        relationships = [
            "founder slice maintains absolute area while representing a smaller percentage of the enlarged post-money circle",
        ]
        view_angle = "top-down notebook sketch"
    else:
        elements = [
            f"hand-sketched educational diagram representing {visual_plan.subject}",
            *[f"clear visual anchor for '{lbl}'" for lbl in visual_plan.labels[:4]],
        ]
        relationships = [
            f"{r.source or concept.name} -> {r.target}: {r.explanation[:60]}"
            for r in concept.relationships[:3]
        ] or [f"components visually demonstrate how {concept.name} operates"]

    background = (
        "clean white isolated background suitable for notebook compositing"
        if theme in {ThemeName.COLOURFUL_WHITEBOARD, ThemeName.WHITEBOARD_CLASSROOM}
        else "clean warm ivory off-white paper background with subtle pencil grain"
    )

    objective = (
        concept.why_it_matters
        or f"Visually explain {concept.name}: {concept.definition[:140]}"
    )

    return ImagePrompt(
        subject=visual_plan.subject,
        educational_objective=objective,
        visual_elements=elements,
        relationships=relationships,
        view_angle=view_angle,
        style=style,
        background=background,
        aspect_ratio=visual_plan.aspect_ratio or "4:3",
        placement=visual_plan.placement or VisualPlacement.BESIDE_EXPLANATION,
        required_labels=list(visual_plan.labels),
    )
