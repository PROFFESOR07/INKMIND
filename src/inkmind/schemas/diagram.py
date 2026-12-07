"""Diagram and visual specification Pydantic schemas."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, model_validator


class DiagramType(str, Enum):
    """Supported purposeful educational diagram types."""

    FLOWCHART = "flowchart"
    CONCEPT_MAP = "concept_map"
    MIND_MAP = "mind_map"
    TIMELINE = "timeline"
    COMPARISON = "comparison"
    PROCESS = "process"
    MATH_ILLUSTRATION = "math_illustration"
    ANNOTATED_ILLUSTRATION = "annotated_illustration"


class DiagramNodeShape(str, Enum):
    RECT = "rect"
    ROUNDED = "rounded"
    PILL = "pill"
    DIAMOND = "diamond"
    CIRCLE = "circle"
    NOTE = "note"


class DiagramNode(BaseModel):
    """A labeled node inside a diagram."""

    id: str = Field(..., min_length=1)
    label: str = Field(..., min_length=1)
    sublabel: str | None = None
    group: str | None = None
    shape: DiagramNodeShape = DiagramNodeShape.ROUNDED
    role: str = Field(default="default", description="default | primary | accent | warning | formula")
    x: float | None = Field(default=None, description="Optional normalized/pixel x coordinate.")
    y: float | None = Field(default=None, description="Optional normalized/pixel y coordinate.")


class DiagramEdge(BaseModel):
    """A directed or undirected connection between two nodes."""

    source: str = Field(..., min_length=1)
    target: str = Field(..., min_length=1)
    label: str | None = None
    style: str = Field(default="solid", description="solid | dashed | curved")
    bidirectional: bool = False


class DiagramCallout(BaseModel):
    """An explanatory annotation box or marker attached to a diagram region or node."""

    target_node_id: str | None = None
    text: str = Field(..., min_length=1)
    position: str = Field(default="bottom", description="top | right | bottom | left")


class DiagramMetadata(BaseModel):
    """Metadata produced alongside a generated SVG diagram."""

    diagram_type: DiagramType
    generator: str = "inkmind.diagrams"
    node_count: int = 0
    edge_count: int = 0
    width: int = 760
    height: int = 420
    style_theme: str = "minimal_notebook"
    warnings: list[str] = Field(default_factory=list)


class Diagram(BaseModel):
    """Complete diagram model holding specification and/or rendered SVG."""

    id: str = Field(default="diagram_1")
    title: str = Field(..., min_length=1)
    diagram_type: DiagramType = DiagramType.CONCEPT_MAP
    concept: str = Field(..., min_length=1, description="Primary concept illustrated.")
    caption: str | None = None
    nodes: list[DiagramNode] = Field(default_factory=list)
    edges: list[DiagramEdge] = Field(default_factory=list)
    callouts: list[DiagramCallout] = Field(default_factory=list)
    parameters: dict[str, Any] = Field(
        default_factory=dict,
        description="Type-specific hints (e.g., math curve type, timeline dates, comparison columns).",
    )
    svg_content: str | None = None
    metadata: DiagramMetadata | None = None

    @model_validator(mode="before")
    @classmethod
    def _coerce_simple_labels(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        updated = dict(data)
        if not updated.get("title") and updated.get("concept"):
            updated["title"] = str(updated["concept"])
        # Allow string nodes for convenience
        raw_nodes = updated.get("nodes")
        if isinstance(raw_nodes, list):
            normalized_nodes = []
            for idx, n in enumerate(raw_nodes):
                if isinstance(n, str):
                    normalized_nodes.append({"id": f"n{idx+1}", "label": n})
                else:
                    normalized_nodes.append(n)
            updated["nodes"] = normalized_nodes
        return updated
