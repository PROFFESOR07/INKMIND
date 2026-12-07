"""Tests for InkMind Pydantic schemas and validation rules."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from inkmind.schemas import (
    Analogy,
    Chapter,
    Concept,
    CustomThemeSpec,
    Diagram,
    DiagramType,
    Formula,
    LearnerLevel,
    Notebook,
    PageLayout,
    PageSize,
    Section,
    ThemeName,
)


def test_notebook_json_roundtrip() -> None:
    nb = Notebook(
        title="Gradient Descent",
        subject="Machine Learning",
        learner_level=LearnerLevel.INTERMEDIATE,
        theme=ThemeName.MINIMAL_NOTEBOOK,
        chapters=[
            Chapter(
                title="Optimization Basics",
                sections=[
                    Section(
                        heading="What is Gradient Descent?",
                        concepts=[
                            Concept(
                                name="Gradient Descent",
                                definition="First-order iterative optimization method.",
                                explanation="Moves opposite the local gradient to decrease loss.",
                                analogy=Analogy(
                                    scenario="Ball rolling down a hill",
                                    mapping="Slope is gradient; height is loss.",
                                    limitations="High dimensions have saddle points.",
                                ),
                                formulas=[Formula(expression=r"\theta_{t+1} = \theta_t - \eta \nabla J(\theta_t)")],
                                visuals=[
                                    Diagram(
                                        title="Loss Curve",
                                        diagram_type=DiagramType.MATH_ILLUSTRATION,
                                        concept="Gradient Descent",
                                    )
                                ],
                            )
                        ],
                    )
                ],
            )
        ],
    )
    raw = nb.model_dump_json()
    restored = Notebook.model_validate_json(raw)
    assert restored.title == "Gradient Descent"
    assert restored.all_concepts()[0].formulas[0].latex.startswith(r"\theta")
    assert restored.page_layout.width_mm == 210.0
    assert restored.page_layout.height_mm == 297.0


def test_custom_theme_color_cap_enforced() -> None:
    with pytest.raises(ValidationError):
        CustomThemeSpec(accent_colors=["#111111", "#222222", "#333333", "#444444"])


def test_page_layout_presets() -> None:
    landscape = PageLayout(page_size=PageSize.A4_LANDSCAPE)
    assert landscape.width_mm == 297.0
    assert landscape.height_mm == 210.0

    letter = PageLayout(page_size=PageSize.US_LETTER)
    assert letter.width_mm == 215.9
    assert letter.height_mm == 279.4
