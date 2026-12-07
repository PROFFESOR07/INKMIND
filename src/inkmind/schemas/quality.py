"""Quality assurance and validation schemas."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class IssueSeverity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


class IssueCategory(str, Enum):
    EDUCATIONAL_ACCURACY = "educational_accuracy"
    COMPLETENESS = "completeness"
    VISUAL_QUALITY = "visual_quality"
    EXPORT_INTEGRITY = "export_integrity"


class QualityIssue(BaseModel):
    """Single actionable finding from notebook or export validation."""

    severity: IssueSeverity
    category: IssueCategory
    code: str = Field(..., min_length=1)
    message: str = Field(..., min_length=1)
    location: str | None = None
    suggestion: str | None = None


class QualityMetrics(BaseModel):
    """Quantitative metrics computed across educational, visual, and export checks."""

    chapter_count: int = 0
    section_count: int = 0
    concept_count: int = 0
    formula_count: int = 0
    diagram_count: int = 0
    example_count: int = 0
    source_reference_count: int = 0
    source_concept_coverage: float = Field(default=1.0, ge=0.0, le=1.0)
    rendered_page_count: int = 0
    overflow_pages: list[int] = Field(default_factory=list)
    empty_pages: list[int] = Field(default_factory=list)
    underutilized_pages: list[int] = Field(default_factory=list)
    broken_diagrams: list[str] = Field(default_factory=list)
    generated_asset_count: int = 0
    pending_illustration_count: int = 0
    duplicate_assets: list[str] = Field(default_factory=list)
    disconnected_illustrations: list[str] = Field(default_factory=list)
    overlong_text_blocks: list[str] = Field(default_factory=list)
    vision_review_status: str = "not_run"
    vision_review_notes: list[str] = Field(default_factory=list)
    verified_exports: dict[str, bool] = Field(default_factory=dict)


class QualityReport(BaseModel):
    """Comprehensive validation report returned by validate_notebook."""

    passed: bool
    score: float = Field(..., ge=0.0, le=100.0)
    summary: str
    checks_run: list[str] = Field(default_factory=list)
    metrics: QualityMetrics = Field(default_factory=QualityMetrics)
    issues: list[QualityIssue] = Field(default_factory=list)

    def error_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == IssueSeverity.ERROR)

    def warning_count(self) -> int:
        return sum(1 for i in self.issues if i.severity == IssueSeverity.WARNING)
