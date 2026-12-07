"""Dispatcher converting Diagram specifications into validated SVG output."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from typing import Any

from inkmind.diagrams.annotated_diagram import render_annotated_or_math_svg
from inkmind.diagrams.comparison import render_comparison_svg
from inkmind.diagrams.concept_map import render_concept_map_svg
from inkmind.diagrams.flowchart import render_flowchart_svg
from inkmind.diagrams.mindmap import render_mindmap_svg
from inkmind.diagrams.timeline import render_timeline_svg
from inkmind.exceptions import DiagramGenerationError
from inkmind.schemas.diagram import (
    Diagram,
    DiagramEdge,
    DiagramMetadata,
    DiagramNode,
    DiagramType,
)


def _validate_svg(svg_content: str) -> None:
    try:
        root = ET.fromstring(svg_content)
    except ET.ParseError as exc:
        raise DiagramGenerationError(f"Generated SVG is malformed XML: {exc}") from exc
    if not root.tag.endswith("svg"):
        raise DiagramGenerationError("Generated XML does not have an <svg> root element.")


def generate_diagram_for_spec(diagram: Diagram, *, style: str | None = None) -> Diagram:
    """Render SVG content for an existing `Diagram` specification."""
    effective_style = style or (diagram.metadata.style_theme if diagram.metadata else "minimal_notebook")

    dtype = diagram.diagram_type
    if dtype in {DiagramType.FLOWCHART, DiagramType.PROCESS}:
        svg, w, h = render_flowchart_svg(diagram, style=effective_style)
    elif dtype == DiagramType.MIND_MAP:
        svg, w, h = render_mindmap_svg(diagram, style=effective_style)
    elif dtype == DiagramType.CONCEPT_MAP:
        svg, w, h = render_concept_map_svg(diagram, style=effective_style)
    elif dtype == DiagramType.TIMELINE:
        svg, w, h = render_timeline_svg(diagram, style=effective_style)
    elif dtype == DiagramType.COMPARISON:
        svg, w, h = render_comparison_svg(diagram, style=effective_style)
    elif dtype in {DiagramType.MATH_ILLUSTRATION, DiagramType.ANNOTATED_ILLUSTRATION}:
        svg, w, h = render_annotated_or_math_svg(diagram, style=effective_style)
    else:
        raise DiagramGenerationError(f"Unsupported diagram type: {dtype}")

    _validate_svg(svg)

    metadata = DiagramMetadata(
        diagram_type=dtype,
        node_count=len(diagram.nodes),
        edge_count=len(diagram.edges),
        width=w,
        height=h,
        style_theme=effective_style,
    )
    return diagram.model_copy(update={"svg_content": svg, "metadata": metadata})


def generate_diagram(
    *,
    concept: str,
    diagram_type: DiagramType | str = DiagramType.CONCEPT_MAP,
    labels: list[str] | None = None,
    relationships: list[tuple[str, str, str] | dict[str, str]] | None = None,
    title: str | None = None,
    style: str | None = None,
    parameters: dict[str, Any] | None = None,
) -> Diagram:
    """High-level helper used by MCP tools and note composer to create an SVG diagram."""
    try:
        dtype = diagram_type if isinstance(diagram_type, DiagramType) else DiagramType(str(diagram_type).lower())
    except ValueError as exc:
        valid = ", ".join(d.value for d in DiagramType)
        raise DiagramGenerationError(
            f"Unsupported diagram_type '{diagram_type}'. Supported types: {valid}."
        ) from exc

    clean_labels = labels or [concept]
    nodes: list[DiagramNode] = []
    label_to_id: dict[str, str] = {}
    for idx, lbl in enumerate(clean_labels, start=1):
        nid = f"n{idx}"
        nodes.append(DiagramNode(id=nid, label=lbl, role="primary" if idx == 1 else "default"))
        label_to_id[lbl.lower()] = nid

    edges: list[DiagramEdge] = []
    for rel in relationships or []:
        if isinstance(rel, dict):
            src_raw = str(rel.get("source", ""))
            tgt_raw = str(rel.get("target", ""))
            lbl_raw = rel.get("label") or rel.get("relationship")
        elif isinstance(rel, (list, tuple)) and len(rel) >= 2:
            src_raw = str(rel[0])
            tgt_raw = str(rel[1])
            lbl_raw = str(rel[2]) if len(rel) >= 3 else None
        else:
            continue

        for raw in (src_raw, tgt_raw):
            if raw and raw.lower() not in label_to_id:
                nid = f"n{len(nodes) + 1}"
                nodes.append(DiagramNode(id=nid, label=raw))
                label_to_id[raw.lower()] = nid

        if src_raw.lower() in label_to_id and tgt_raw.lower() in label_to_id:
            edges.append(
                DiagramEdge(
                    source=label_to_id[src_raw.lower()],
                    target=label_to_id[tgt_raw.lower()],
                    label=lbl_raw,
                )
            )

    spec = Diagram(
        id=f"diag_{''.join(c.lower() if c.isalnum() else '_' for c in concept)[:24].strip('_') or '1'}",
        title=title or f"{concept} ({dtype.value.replace('_', ' ').title()})",
        diagram_type=dtype,
        concept=concept,
        nodes=nodes,
        edges=edges,
        parameters=parameters or {},
    )
    return generate_diagram_for_spec(spec, style=style)
