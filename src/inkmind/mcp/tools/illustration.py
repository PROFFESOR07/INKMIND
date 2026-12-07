"""MCP tool implementation: generate_illustration."""

from __future__ import annotations

from typing import Any

from inkmind.config import InkMindSettings
from inkmind.imaging.manager import ImageGenerationManager
from inkmind.imaging.providers import get_image_provider
from inkmind.schemas.concept import Concept
from inkmind.schemas.visual import (
    ImagePrompt,
    IllustrationPriority,
    VisualPlacement,
    VisualPlan,
    VisualType,
)


def run_generate_illustration(
    subject: str,
    *,
    concept_name: str | None = None,
    educational_objective: str | None = None,
    visual_elements: list[str] | None = None,
    style: str = "hand_drawn_scientific_illustration",
    aspect_ratio: str = "4:3",
    labels: list[str] | None = None,
    annotations: list[str] | None = None,
    placement: str = "beside_explanation",
    image_provider: str | None = None,
    image_quality: str | None = None,
    transparent_background: bool = False,
    settings: InkMindSettings | None = None,
) -> dict[str, Any]:
    """Generate a concept-specific educational raster illustration (or honest pending status)."""
    cfg = settings or InkMindSettings()
    provider = get_image_provider(cfg, provider_override=image_provider)
    manager = ImageGenerationManager(provider=provider, settings=cfg)

    cname = concept_name or subject[:48]
    prompt = ImagePrompt(
        subject=subject,
        educational_objective=educational_objective or f"Illustrate {cname} clearly for study notes.",
        visual_elements=visual_elements or [subject],
        style=style,
        aspect_ratio=aspect_ratio,
        placement=VisualPlacement(placement),
        required_labels=labels or [],
    )
    plan = VisualPlan(
        priority=IllustrationPriority.ESSENTIAL,
        visual_type=VisualType.GENERATED_ILLUSTRATION,
        subject=subject,
        style=style,
        aspect_ratio=aspect_ratio,
        labels=labels or [],
        annotations=annotations or [],
        placement=VisualPlacement(placement),
        image_prompt=prompt,
    )
    concept = Concept(
        name=cname,
        definition=educational_objective or subject,
        explanation=educational_objective or subject,
        visual_plan=plan,
    )

    asset = manager.generate_for_concept(
        concept,
        quality=image_quality,
        transparent_background=transparent_background,
    )
    return {
        "asset": asset.model_dump(mode="json"),
        "provider": provider.name,
        "provider_mode": provider.mode.value,
        "status": asset.status,
        "file_path": asset.file_path,
        "prompt": prompt.model_dump(mode="json"),
    }
