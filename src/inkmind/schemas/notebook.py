"""Notebook, extraction, analysis, and page layout Pydantic schemas."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator

from inkmind.schemas.concept import (
    Concept,
    ConceptRelationship,
    EpistemicTag,
    Example,
    Formula,
    SourceReference,
)
from inkmind.schemas.diagram import Diagram, DiagramType
from inkmind.schemas.visual import (
    ContentDensity,
    HandwritingStyle,
    PageFlowMode,
    PageOrientation,
)


class ThemeName(str, Enum):
    """Built-in visual themes (2.0 primary + 1.0 backward-compatible aliases + custom)."""

    # InkMind 2.0 themes
    ACADEMIC_SKETCHBOOK = "academic_sketchbook"
    COLOURFUL_WHITEBOARD = "colourful_whiteboard"
    ENGINEERING_JOURNAL = "engineering_journal"
    ILLUSTRATED_SCIENCE_NOTEBOOK = "illustrated_science_notebook"
    PERSONAL_STUDY_JOURNAL = "personal_study_journal"
    CUSTOM = "custom"

    # InkMind 1.0 backward-compatible names
    MINIMAL_NOTEBOOK = "minimal_notebook"
    WHITEBOARD_CLASSROOM = "whiteboard_classroom"
    ENGINEERING_NOTES = "engineering_notes"
    VISUAL_MIND_MAP = "visual_mind_map"


class LearnerLevel(str, Enum):
    """Adaptive pedagogical depth levels."""

    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"
    EXAM_REVISION = "exam_revision"


class NoteMode(str, Enum):
    """High-level note-taking strategy."""

    COMPREHENSIVE = "comprehensive"
    CONCISE = "concise"
    REVISION = "revision"
    VISUAL_MAP = "visual_map"
    LECTURE_SYNTHESIS = "lecture_synthesis"


class PageSize(str, Enum):
    """Supported physical/logical page dimensions."""

    A4_PORTRAIT = "A4_portrait"
    A4_LANDSCAPE = "A4_landscape"
    US_LETTER = "US_letter"
    CUSTOM = "custom"


PAGE_DIMENSIONS_MM: dict[PageSize, tuple[float, float]] = {
    PageSize.A4_PORTRAIT: (210.0, 297.0),
    PageSize.A4_LANDSCAPE: (297.0, 210.0),
    PageSize.US_LETTER: (215.9, 279.4),
    PageSize.CUSTOM: (210.0, 297.0),
}


class CustomThemeSpec(BaseModel):
    """User- or LLM-specified visual theme configuration (max 4 primary accent/ink colors)."""

    name: str = "custom"
    background: str = "#FCFBF7"
    paper_pattern: str = Field(default="lined", description="lined | grid | dot | sketch_paper | blank")
    primary_ink: str = "#1F2937"
    accent_colors: list[str] = Field(
        default_factory=lambda: ["#2563EB", "#16A34A", "#F59E0B"],
        description="Up to 3 accent colors (4 total ink/accent colors including primary_ink).",
    )
    pen_color: str | None = None
    highlighter_color: str | None = None
    illustration_style: str = "hand_drawn_scientific_illustration"
    handwriting_style: HandwritingStyle | None = None
    content_density: ContentDensity | None = None
    page_orientation: PageOrientation | None = None
    heading_font: str = "Caveat"
    body_font: str = "Patrick Hand"
    mono_font: str = "JetBrains Mono"
    heading_style: str = Field(default="underlined", description="underlined | boxed | marker | clean")
    annotation_style: str = Field(default="margin_callout", description="margin_callout | sticky | inline")
    diagram_style: str = Field(default="hand_drawn", description="hand_drawn | crisp_technical | organic")

    @model_validator(mode="before")
    @classmethod
    def _sync_pen_colors(cls, data: Any) -> Any:
        if isinstance(data, dict):
            updated = dict(data)
            if updated.get("pen_color") and "primary_ink" not in updated:
                updated["primary_ink"] = updated["pen_color"]
            if updated.get("highlighter_color") and "accent_colors" not in updated:
                updated["accent_colors"] = ["#2563EB", "#16A34A", updated["highlighter_color"]]
            return updated
        return data

    @field_validator("accent_colors")
    @classmethod
    def _limit_accent_colors(cls, value: list[str]) -> list[str]:
        if len(value) > 3:
            raise ValueError(
                "Visual quality rule: use at most 4 primary ink/accent colors per page "
                "(1 primary_ink + up to 3 accent_colors)."
            )
        return value


class PageLayout(BaseModel):
    """Page dimension, orientation, density, margin, and pagination configuration."""

    page_size: PageSize = PageSize.A4_PORTRAIT
    orientation: PageOrientation = PageOrientation.PORTRAIT
    content_density: ContentDensity = ContentDensity.COMPACT
    page_flow: PageFlowMode = PageFlowMode.CONTINUOUS
    minimize_blank_space: bool = True
    width_mm: float = Field(default=210.0, gt=50.0, le=1000.0)
    height_mm: float = Field(default=297.0, gt=50.0, le=1000.0)
    margin_top_mm: float = Field(default=13.0, ge=5.0, le=60.0)
    margin_right_mm: float = Field(default=13.0, ge=5.0, le=60.0)
    margin_bottom_mm: float = Field(default=13.0, ge=5.0, le=60.0)
    margin_left_mm: float = Field(default=15.0, ge=5.0, le=60.0)
    columns: int = Field(default=2, ge=1, le=3)
    margin_ratio: float = Field(default=0.22, ge=0.0, le=0.4)
    show_page_numbers: bool = True
    show_source_references: bool = True
    show_margin_notes: bool = True
    dpi: int = Field(default=200, ge=72, le=600)

    @model_validator(mode="before")
    @classmethod
    def _apply_preset_dimensions(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        updated = dict(data)
        ps_raw = updated.get("page_size", PageSize.A4_PORTRAIT)
        try:
            ps = PageSize(ps_raw)
        except ValueError:
            ps = PageSize.A4_PORTRAIT

        orient_raw = updated.get("orientation")
        if ps == PageSize.A4_LANDSCAPE and not orient_raw:
            updated["orientation"] = PageOrientation.LANDSCAPE.value
            orient_raw = PageOrientation.LANDSCAPE.value

        if ps != PageSize.CUSTOM and ("width_mm" not in updated or "height_mm" not in updated):
            w, h = PAGE_DIMENSIONS_MM[ps]
            if orient_raw == PageOrientation.LANDSCAPE.value and w < h:
                w, h = h, w
            elif orient_raw == PageOrientation.PORTRAIT.value and w > h:
                w, h = h, w
            updated.setdefault("width_mm", w)
            updated.setdefault("height_mm", h)

        density_raw = updated.get("content_density")
        if density_raw == ContentDensity.DESCRIPTIVE.value and "columns" not in updated:
            updated["columns"] = 1
            updated.setdefault("margin_ratio", 0.28)
        elif density_raw == ContentDensity.REVISION.value and "columns" not in updated:
            updated["columns"] = 2
            updated.setdefault("margin_ratio", 0.14)
        return updated


PaperLayout = PageLayout


class ComparisonTable(BaseModel):
    """Structured comparison matrix rendered cleanly across themes."""

    title: str
    headers: list[str] = Field(..., min_length=2)
    rows: list[list[str]] = Field(default_factory=list)
    caption: str | None = None


class Section(BaseModel):
    """A focused topic section within a chapter."""

    id: str = ""
    heading: str = Field(..., min_length=1)
    learning_objective: str | None = None
    intro: str | None = None
    concepts: list[Concept] = Field(default_factory=list)
    comparison_tables: list[ComparisonTable] = Field(default_factory=list)
    diagrams: list[Diagram] = Field(default_factory=list)
    sticky_notes: list[str] = Field(default_factory=list)
    source_references: list[SourceReference] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def _ensure_id(cls, data: Any) -> Any:
        if isinstance(data, dict) and not data.get("id") and data.get("heading"):
            slug = "".join(c.lower() if c.isalnum() else "_" for c in str(data["heading"]))
            data = {**data, "id": "_".join(p for p in slug.split("_") if p) or "section"}
        return data


class Chapter(BaseModel):
    """Logical chapter organizing related sections into a learning progression."""

    id: str = ""
    title: str = Field(..., min_length=1)
    subtitle: str | None = None
    overview: str | None = None
    prerequisites: list[str] = Field(default_factory=list)
    sections: list[Section] = Field(default_factory=list)
    source_references: list[SourceReference] = Field(default_factory=list)

    @model_validator(mode="before")
    @classmethod
    def _ensure_id(cls, data: Any) -> Any:
        if isinstance(data, dict) and not data.get("id") and data.get("title"):
            slug = "".join(c.lower() if c.isalnum() else "_" for c in str(data["title"]))
            data = {**data, "id": "_".join(p for p in slug.split("_") if p) or "chapter"}
        return data


class Notebook(BaseModel):
    """Canonical structured educational notebook consumed by all renderers and exporters."""

    id: str = "inkmind_notebook"
    title: str = Field(..., min_length=1)
    subtitle: str | None = None
    subject: str = Field(..., min_length=1)
    learner_level: LearnerLevel = LearnerLevel.INTERMEDIATE
    note_mode: NoteMode = NoteMode.COMPREHENSIVE
    theme: ThemeName = ThemeName.ACADEMIC_SKETCHBOOK
    custom_theme: CustomThemeSpec | None = None
    content_density: ContentDensity = ContentDensity.COMPACT
    handwriting_style: HandwritingStyle | None = None
    page_layout: PageLayout = Field(default_factory=PageLayout)
    image_generation_status: dict[str, Any] = Field(default_factory=dict)
    learning_objectives: list[str] = Field(default_factory=list)
    prerequisites: list[str] = Field(default_factory=list)
    chapters: list[Chapter] = Field(default_factory=list)
    glossary: dict[str, str] = Field(default_factory=dict)
    sources: list[SourceReference] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _validate_custom_theme(self) -> Notebook:
        if self.theme == ThemeName.CUSTOM and self.custom_theme is None:
            self.custom_theme = CustomThemeSpec()
        return self

    def all_concepts(self) -> list[Concept]:
        """Flatten all concepts across chapters and sections in reading order."""
        items: list[Concept] = []
        for chapter in self.chapters:
            for section in chapter.sections:
                items.extend(section.concepts)
        return items

    def all_diagrams(self) -> list[Diagram]:
        """Collect all diagrams attached to sections or individual concepts."""
        items: list[Diagram] = []
        for chapter in self.chapters:
            for section in chapter.sections:
                items.extend(section.diagrams)
                for concept in section.concepts:
                    for vis in concept.visuals:
                        if isinstance(vis, Diagram):
                            items.append(vis)
        return items


# ---------------------------------------------------------------------------
# Extraction & Analysis pipeline schemas
# ---------------------------------------------------------------------------


class ExtractedTable(BaseModel):
    """Tabular structure extracted from a document."""

    page_or_slide: int | None = None
    caption: str | None = None
    headers: list[str] = Field(default_factory=list)
    rows: list[list[str]] = Field(default_factory=list)


class ExtractedImageRef(BaseModel):
    """Reference to an embedded image or diagram detected in a source document."""

    page_or_slide: int | None = None
    image_index: int = 0
    width: int | None = None
    height: int | None = None
    alt_text: str | None = None
    description: str | None = None


class ExtractedSegment(BaseModel):
    """Single page, slide, or logical chunk from an extracted document."""

    index: int = Field(..., ge=1, description="1-based segment (page/slide/chunk) index.")
    label: str = Field(default="page", description="page | slide | section | chunk")
    heading: str | None = None
    text: str = ""
    speaker_notes: str | None = None
    headings: list[str] = Field(default_factory=list)
    tables: list[ExtractedTable] = Field(default_factory=list)
    image_refs: list[ExtractedImageRef] = Field(default_factory=list)
    is_scanned: bool = False
    ocr_used: bool = False
    word_count: int = 0


class ExtractedDocument(BaseModel):
    """Unified representation of any ingested document or topic input."""

    source_id: str = "doc_1"
    source_name: str
    source_type: str = Field(..., description="pdf | pptx | docx | markdown | text | url | topic")
    source_path: str | None = None
    title: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    full_text: str = ""
    segments: list[ExtractedSegment] = Field(default_factory=list)
    headings: list[str] = Field(default_factory=list)
    tables: list[ExtractedTable] = Field(default_factory=list)
    image_refs: list[ExtractedImageRef] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    chunk_count: int = 1


class DiagramSuggestion(BaseModel):
    """Recommendation for a diagram that clarifies a topic or relationship."""

    concept: str
    diagram_type: DiagramType
    rationale: str
    suggested_labels: list[str] = Field(default_factory=list)
    suggested_relationships: list[tuple[str, str, str]] = Field(default_factory=list)


class TopicNode(BaseModel):
    """Hierarchical topic/subtopic candidate extracted during analysis."""

    name: str
    subtopics: list[str] = Field(default_factory=list)
    key_terms: list[str] = Field(default_factory=list)
    summary: str = ""
    source_references: list[SourceReference] = Field(default_factory=list)


class ContentAnalysis(BaseModel):
    """Structured pedagogical analysis produced before note composition."""

    subject: str
    inferred_level: LearnerLevel = LearnerLevel.INTERMEDIATE
    learning_objectives: list[str] = Field(default_factory=list)
    main_topics: list[TopicNode] = Field(default_factory=list)
    subtopics: list[str] = Field(default_factory=list)
    prerequisites: list[str] = Field(default_factory=list)
    concept_dependencies: list[ConceptRelationship] = Field(default_factory=list)
    important_definitions: dict[str, str] = Field(default_factory=dict)
    formulas: list[Formula] = Field(default_factory=list)
    examples: list[Example] = Field(default_factory=list)
    relationships: list[ConceptRelationship] = Field(default_factory=list)
    suggested_diagrams: list[DiagramSuggestion] = Field(default_factory=list)
    missing_context_and_uncertainties: list[str] = Field(default_factory=list)
    epistemic_notes: dict[EpistemicTag, list[str]] = Field(default_factory=dict)
    source_references: list[SourceReference] = Field(default_factory=list)
