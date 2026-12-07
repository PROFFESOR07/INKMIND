"""InkMind 2.0 visual intelligence, handwriting kinematics, image prompt, and asset schemas."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, model_validator


class ContentDensity(str, Enum):
    """Paper space utilization density modes."""

    COMPACT = "compact"
    DESCRIPTIVE = "descriptive"
    REVISION = "revision"


class IllustrationPriority(str, Enum):
    """Pedagogical classification of whether a concept benefits from an illustration."""

    ESSENTIAL = "essential"
    HELPFUL = "helpful"
    OPTIONAL = "optional"
    NONE = "none"


class VisualType(str, Enum):
    """Kind of visual asset planned for a concept."""

    GENERATED_ILLUSTRATION = "generated_illustration"
    VECTOR_DIAGRAM = "vector_diagram"
    ANNOTATED_SKETCH = "annotated_sketch"
    NONE = "none"


class VisualPlacement(str, Enum):
    """Paper-aware spatial placement relative to the concept explanation."""

    BESIDE_EXPLANATION = "beside_explanation"
    ABOVE_EXPLANATION = "above_explanation"
    BELOW_EXPLANATION = "below_explanation"
    FULL_WIDTH = "full_width"
    MARGIN = "margin"


class IllustrationStyle(str, Enum):
    """Notebook-native hand-drawn aesthetic for generated illustrations."""

    HAND_DRAWN_SCIENTIFIC = "hand_drawn_scientific_illustration"
    PENCIL_SKETCH = "pencil_sketch"
    INK_AND_WASH = "ink_and_wash"
    MARKER_DIAGRAM = "marker_diagram"
    TECHNICAL_CROSS_SECTION = "technical_cross_section"
    COLORED_PENCIL = "colored_pencil"
    MINIMAL_LINE_ART = "minimal_line_art"


class HandwritingBackendType(str, Enum):
    """Pluggable handwriting engine backend options."""

    LOCAL_KINEMATIC = "local_kinematic"
    FONT_ONLY = "font_only"
    EXTERNAL_SYNTHESIS = "external_synthesis"


class PageOrientation(str, Enum):
    PORTRAIT = "portrait"
    LANDSCAPE = "landscape"


class PageFlowMode(str, Enum):
    """Controls how topics paginate across notebook sheets."""

    CONTINUOUS = "continuous"
    TOPIC_ALIGNED = "topic_aligned"


class ImagePrompt(BaseModel):
    """Detailed, concept-specific visual prompt specification for AI image generators."""

    subject: str = Field(..., min_length=3, description="Concrete visual scene or object to illustrate.")
    educational_objective: str = Field(..., min_length=3, description="What conceptual insight the visual conveys.")
    visual_elements: list[str] = Field(default_factory=list, description="Explicit objects, trajectories, or components.")
    relationships: list[str] = Field(default_factory=list, description="How visual elements interact spatially.")
    view_angle: str = Field(default="clear front or slight three-quarter educational view")
    style: str = Field(default=IllustrationStyle.HAND_DRAWN_SCIENTIFIC.value)
    background: str = Field(default="clean warm white paper background, easy to integrate on notebook paper")
    aspect_ratio: str = Field(default="4:3", description="Target aspect ratio: 4:3 | 16:9 | 1:1 | 3:2")
    placement: VisualPlacement = VisualPlacement.BESIDE_EXPLANATION
    required_labels: list[str] = Field(
        default_factory=list,
        description="Conceptual labels rendered separately by InkMind to guarantee exact spelling.",
    )
    negative_constraints: list[str] = Field(
        default_factory=lambda: [
            "no long text blocks or paragraphs embedded in the image",
            "no stock-photo look",
            "no cluttered background",
            "no watermarks",
        ]
    )

    def to_provider_prompt(self) -> str:
        """Compile structured fields into a crisp, provider-ready text prompt."""
        elements = "; ".join(self.visual_elements) if self.visual_elements else self.subject
        rels = "; ".join(self.relationships) if self.relationships else ""
        style_label = self.style.replace("_", " ")
        parts = [
            f"Educational {style_label} showing {self.subject}.",
            f"Educational goal: {self.educational_objective}.",
            f"Key visual elements: {elements}.",
        ]
        if rels:
            parts.append(f"Spatial relationships: {rels}.")
        parts.extend([
            f"Camera/view: {self.view_angle}.",
            f"Background: {self.background}.",
            "Keep the illustration unlabelled or nearly text-free so handwritten labels can be overlaid cleanly.",
            "Avoid: " + ", ".join(self.negative_constraints) + ".",
        ])
        return " ".join(parts)


class VisualPlan(BaseModel):
    """Pedagogical visual plan attached optionally to a concept."""

    priority: IllustrationPriority = IllustrationPriority.HELPFUL
    visual_type: VisualType = VisualType.GENERATED_ILLUSTRATION
    subject: str = Field(..., min_length=2)
    style: str = Field(default=IllustrationStyle.HAND_DRAWN_SCIENTIFIC.value)
    aspect_ratio: str = Field(default="4:3")
    labels: list[str] = Field(default_factory=list)
    annotations: list[str] = Field(default_factory=list)
    placement: VisualPlacement = VisualPlacement.BESIDE_EXPLANATION
    rationale: str | None = None
    image_prompt: ImagePrompt | None = None
    pregenerated_asset_path: str | None = Field(
        default=None,
        description="Optional path to an already-generated raster illustration supplied by user/agent.",
    )
    pregenerated_image_base64: str | None = Field(
        default=None,
        description=(
            "Optional raw base64 string or `data:image/...;base64,...` URI of an illustration generated "
            "natively by the host LLM (ChatGPT, Claude, Gemini) without an external image API key."
        ),
    )

    @model_validator(mode="before")
    @classmethod
    def _accept_type_alias(cls, data: Any) -> Any:
        if isinstance(data, dict) and "type" in data and "visual_type" not in data:
            data = {**data, "visual_type": data["type"]}
        return data


class AssetMetadata(BaseModel):
    """Provenance, dimensions, QC flags, and caching telemetry for a generated raster asset."""

    provider: str = "none"
    provider_mode: str = Field(default="none", description="external_paid | local | mock | pregenerated | none")
    model: str = ""
    prompt_hash: str = ""
    width: int = 0
    height: int = 0
    format: str = "png"
    aspect_ratio: str = "4:3"
    has_transparency: bool = False
    cached: bool = False
    generation_time_ms: int = 0
    is_mock: bool = False
    qc_passed: bool = True
    qc_warnings: list[str] = Field(default_factory=list)
    error: str | None = None


class GeneratedAsset(BaseModel):
    """Verified raster illustration asset paired with separate handwritten overlay labels."""

    id: str = "asset_1"
    concept_id: str = ""
    concept_name: str = ""
    file_path: str | None = None
    prompt_used: str = ""
    status: str = Field(
        default="generated",
        description="generated | cached | pending_no_provider | awaiting_host_llm_image | failed | mocked",
    )
    metadata: AssetMetadata = Field(default_factory=AssetMetadata)
    overlay_labels: list[str] = Field(default_factory=list)
    overlay_annotations: list[str] = Field(default_factory=list)
    placement: VisualPlacement = VisualPlacement.BESIDE_EXPLANATION
    aspect_ratio: str = "4:3"


class HandwritingStyle(BaseModel):
    """Consistent writer identity & kinematic stroke parameters across a notebook."""

    profile: str = Field(
        default="academic_ink",
        description="academic_ink | colourful_marker | engineering_draft | science_pen | casual_journal | custom",
    )
    backend: HandwritingBackendType = HandwritingBackendType.LOCAL_KINEMATIC
    heading_font: str = "Caveat"
    body_font: str = "Patrick Hand"
    annotation_font: str = "Caveat"
    mono_font: str = "JetBrains Mono"
    pen_color: str = "#1A202C"
    secondary_pen_color: str = "#1D4ED8"
    highlighter_color: str = "#FEF08A"
    pen_thickness_px: float = Field(default=1.0, ge=0.5, le=3.5)
    baseline_jitter_px: float = Field(default=0.85, ge=0.0, le=3.0)
    letter_spacing_jitter_em: float = Field(default=0.015, ge=0.0, le=0.08)
    line_spacing_scale: float = Field(default=1.0, ge=0.8, le=1.6)
    slant_deg: float = Field(default=-0.6, ge=-5.0, le=5.0)
    underline_style: str = Field(default="wavy_pen", description="wavy_pen | double_ink | marker_sweep | clean")
    border_roughness: float = Field(default=1.1, ge=0.0, le=3.0)
    synthesis_endpoint: str | None = None
