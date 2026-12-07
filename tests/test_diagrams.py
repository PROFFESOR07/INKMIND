"""Tests for all 8 SVG diagram types and XML validation."""

from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest

from inkmind.diagrams import generate_diagram
from inkmind.exceptions import DiagramGenerationError
from inkmind.schemas import DiagramType


@pytest.mark.parametrize(
    "dtype",
    [
        DiagramType.FLOWCHART,
        DiagramType.PROCESS,
        DiagramType.CONCEPT_MAP,
        DiagramType.MIND_MAP,
        DiagramType.TIMELINE,
        DiagramType.COMPARISON,
        DiagramType.MATH_ILLUSTRATION,
        DiagramType.ANNOTATED_ILLUSTRATION,
    ],
)
def test_all_diagram_types_produce_valid_svg(dtype: DiagramType) -> None:
    diag = generate_diagram(
        concept="Gradient Descent",
        diagram_type=dtype,
        labels=["Loss Function", "Gradient", "Learning Rate", "Weight Update"],
        relationships=[
            ("Loss Function", "Gradient", "differentiate"),
            ("Gradient", "Weight Update", "direction"),
            ("Learning Rate", "Weight Update", "scales"),
        ],
        style="minimal_notebook",
    )
    assert diag.svg_content is not None
    assert "NaN" not in diag.svg_content
    root = ET.fromstring(diag.svg_content)
    assert root.tag.endswith("svg")
    assert diag.metadata is not None
    assert diag.metadata.width > 0 and diag.metadata.height > 0


def test_invalid_diagram_type_raises() -> None:
    with pytest.raises(DiagramGenerationError):
        generate_diagram(concept="Test", diagram_type="nonexistent_diagram")
