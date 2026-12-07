"""Concept-level pedagogical Pydantic schemas."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator

from inkmind.schemas.diagram import Diagram
from inkmind.schemas.visual import GeneratedAsset, VisualPlan


class EpistemicTag(str, Enum):
    """Distinguishes source-explicit facts from AI teaching aids and uncertain claims."""

    SOURCE_EXPLICIT = "source_explicit"
    AI_EXPLANATION = "ai_explanation"
    ANALOGY_INTERPRETATION = "analogy_interpretation"
    UNCERTAIN = "uncertain"


class RelationshipType(str, Enum):
    """Typed semantic relationships between concepts."""

    PREREQUISITE = "prerequisite"
    CAUSES = "causes"
    CONTROLS_STEP_SIZE = "controls_step_size"
    CONTROLS = "controls"
    CONTRASTS_WITH = "contrasts_with"
    SIMILAR_TO = "similar_to"
    PART_OF = "part_of"
    SPECIALIZES = "specializes"
    GENERALIZES = "generalizes"
    APPLIED_IN = "applied_in"
    ENABLES = "enables"
    DEPENDS_ON = "depends_on"
    RELATED_TO = "related_to"


class SourceReference(BaseModel):
    """Traceable reference back to a page, slide, section, or URL in source material."""

    source_id: str = Field(default="source_1", description="Logical identifier of the source document.")
    source_name: str = Field(..., description="Filename, title, or URL of the source.")
    page_or_slide: int | None = Field(default=None, ge=1, description="1-based page or slide number.")
    section: str | None = Field(default=None, description="Section heading or slide title.")
    quote: str | None = Field(default=None, description="Short verbatim snippet supporting the note.")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)


class Formula(BaseModel):
    """Mathematical expression with LaTeX and readable plain-text representation."""

    name: str | None = Field(default=None, description="Optional label or equation title.")
    latex: str = Field(..., min_length=1, description="LaTeX formula expression without outer delimiters.")
    plain_text: str | None = Field(
        default=None, description="Readable Unicode/ASCII equivalent for plain text or SVG fallback."
    )
    variables: dict[str, str] = Field(
        default_factory=dict,
        description="Mapping of symbol -> meaning (e.g. {'eta': 'learning rate'}).",
    )
    derivation_note: str | None = Field(
        default=None, description="Brief intuition or step-by-step derivation context."
    )
    inline: bool = False
    source_references: list[SourceReference] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def _accept_expression_alias(cls, data: Any) -> Any:
        if isinstance(data, dict) and "latex" not in data and "expression" in data:
            data = {**data, "latex": data["expression"]}
        return data


class Analogy(BaseModel):
    """Structured real-world analogy explicitly connected to the underlying mechanism."""

    scenario: str = Field(..., min_length=1, description="Relatable real-world scenario.")
    domain: str = Field(
        default="daily_life",
        description="Domain such as physics, finance, engineering, nature, sports, daily_life.",
    )
    mapping: str = Field(..., min_length=1, description="How elements map to the technical concept.")
    limitations: str | None = Field(
        default=None,
        description="Where the analogy breaks down so misconceptions are prevented.",
    )
    epistemic_status: EpistemicTag = EpistemicTag.ANALOGY_INTERPRETATION


class ExampleKind(str, Enum):
    WORKED = "worked"
    NUMERICAL = "numerical"
    REAL_WORLD = "real_world"
    CODE = "code"
    SCENARIO = "scenario"


class Example(BaseModel):
    """Worked, numerical, code, or scenario-based example."""

    title: str | None = None
    kind: ExampleKind = ExampleKind.WORKED
    description: str = Field(..., min_length=1)
    steps: list[str] = Field(default_factory=list)
    code: str | None = None
    language: str | None = None
    result: str | None = None
    source_references: list[SourceReference] = Field(default_factory=list)


class Explanation(BaseModel):
    """Structured pedagogical explanation covering what, why, how, and when."""

    what_it_is: str = Field(..., min_length=1)
    why_it_exists: str | None = None
    how_it_works: str | None = None
    when_used: str | None = None
    epistemic_status: EpistemicTag = EpistemicTag.AI_EXPLANATION

    def as_prose(self) -> str:
        """Render the structured explanation into concise, readable prose."""
        parts = [self.what_it_is.strip()]
        if self.why_it_exists:
            parts.append(self.why_it_exists.strip())
        if self.how_it_works:
            parts.append(self.how_it_works.strip())
        if self.when_used:
            parts.append(f"When used: {self.when_used.strip()}")
        return " ".join(parts)


class ConceptRelationship(BaseModel):
    """Directed or bidirectional relationship between two concepts."""

    source: str | None = Field(default=None, description="Origin concept name (optional if nested).")
    target: str = Field(..., min_length=1, description="Related concept name.")
    relationship: str = Field(
        default=RelationshipType.RELATED_TO.value,
        description="Semantic relation label (e.g., prerequisite, causes, controls_step_size).",
    )
    explanation: str = Field(..., min_length=1, description="Explicit explanation of why they relate.")
    bidirectional: bool = False


class ConfusedTerm(BaseModel):
    """Distinction between two commonly confused terms."""

    term_a: str = Field(..., min_length=1)
    term_b: str = Field(..., min_length=1)
    distinction: str = Field(..., min_length=1)


class MemoryAnchors(BaseModel):
    """High-yield memory aids without overloading every concept."""

    key_takeaways: list[str] = Field(default_factory=list)
    common_misconceptions: list[str] = Field(default_factory=list)
    confused_terms: list[ConfusedTerm] = Field(default_factory=list)
    shortcuts: list[str] = Field(default_factory=list)


class Concept(BaseModel):
    """Core educational unit representing a single concept in a notebook section."""

    id: str = Field(default="", description="Unique slug identifier within the notebook.")
    name: str = Field(..., min_length=1)
    definition: str = Field(..., min_length=1)
    explanation: str | Explanation
    why_it_matters: str | None = None
    prerequisites: list[str] = Field(default_factory=list)
    analogy: Analogy | None = None
    examples: list[Example] = Field(default_factory=list)
    relationships: list[ConceptRelationship] = Field(default_factory=list)
    formulas: list[Formula] = Field(default_factory=list)
    visuals: list[Any] = Field(
        default_factory=list,
        description="Optional Diagram objects or diagram IDs attached to this concept.",
    )
    visual_plan: VisualPlan | None = Field(
        default=None,
        description="Pedagogical visual plan specifying priority, illustration subject, and overlay annotations.",
    )
    generated_asset: GeneratedAsset | None = Field(
        default=None,
        description="Generated or pending raster illustration asset paired with separate handwritten annotations.",
    )
    memory_anchors: MemoryAnchors | None = None
    key_takeaway: str | None = None
    margin_note: str | None = None
    epistemic_status: EpistemicTag = EpistemicTag.SOURCE_EXPLICIT
    source_references: list[SourceReference] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def _normalize_fields(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        updated = dict(data)
        # Accept singular 'example' as in illustrative schema
        if "example" in updated and "examples" not in updated:
            ex = updated.pop("example")
            if ex is not None:
                updated["examples"] = ex if isinstance(ex, list) else [ex]
        if "visuals" in updated and isinstance(updated["visuals"], list):
            updated["visuals"] = [
                Diagram.model_validate(item) if isinstance(item, dict) else item
                for item in updated["visuals"]
            ]
        if not updated.get("id") and updated.get("name"):
            slug = "".join(c.lower() if c.isalnum() else "_" for c in str(updated["name"]))
            updated["id"] = "_".join(part for part in slug.split("_") if part) or "concept"
        return updated

    @field_validator("explanation")
    @classmethod
    def _validate_explanation_non_empty(cls, value: str | Explanation) -> str | Explanation:
        if isinstance(value, str) and not value.strip():
            raise ValueError("Explanation must not be empty.")
        return value

    def explanation_text(self) -> str:
        """Return plain prose representation of explanation regardless of form."""
        if isinstance(self.explanation, Explanation):
            return self.explanation.as_prose()
        return self.explanation.strip()
