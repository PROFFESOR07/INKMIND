"""MCP tool implementation: generate_diagram."""

from __future__ import annotations

from typing import Any

from inkmind.diagrams.dispatcher import generate_diagram


def run_generate_diagram(
    concept: str,
    *,
    diagram_type: str = "concept_map",
    labels: list[str] | None = None,
    relationships: list[list[str] | dict[str, str]] | None = None,
    style: str | None = None,
    title: str | None = None,
    parameters: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Generate a validated SVG diagram and metadata for an educational concept."""
    converted_rels: list[tuple[str, str, str] | dict[str, str]] = []
    for item in relationships or []:
        if isinstance(item, dict):
            converted_rels.append(item)
        elif isinstance(item, list) and len(item) >= 2:
            converted_rels.append(
                (str(item[0]), str(item[1]), str(item[2]) if len(item) >= 3 else "")
            )

    diagram = generate_diagram(
        concept=concept,
        diagram_type=diagram_type,
        labels=labels,
        relationships=converted_rels,
        title=title,
        style=style,
        parameters=parameters,
    )
    return {
        "svg": diagram.svg_content or "",
        "metadata": diagram.metadata.model_dump(mode="json") if diagram.metadata else {},
        "diagram": diagram.model_dump(mode="json"),
    }
