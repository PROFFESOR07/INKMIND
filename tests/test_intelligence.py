"""Tests for pedagogical analysis, concept mapping, analogies, note composition, and quality checks."""

from __future__ import annotations

from inkmind.intelligence import (
    NullLLMProvider,
    analyse_content,
    compose_notes,
    get_llm_provider,
    order_topics_by_prerequisites,
    suggest_analogy,
    validate_notebook,
)
from inkmind.schemas import (
    Chapter,
    Concept,
    ConceptRelationship,
    Formula,
    LearnerLevel,
    Notebook,
    Section,
    TopicNode,
)


def test_offline_analysis_and_prerequisite_ordering() -> None:
    sample_md = """# Machine Learning Optimization
## Gradient Descent
Gradient Descent depends on Loss Function.
$$\\theta_{t+1} = \\theta_t - \\eta \\nabla J(\\theta_t)$$
## Loss Function
Loss Function is defined as a scalar score measuring model prediction error.
"""
    analysis = analyse_content(sample_md)
    assert analysis.subject == "Machine Learning"
    assert len(analysis.formulas) >= 1
    assert "Loss Function" in analysis.important_definitions

    topics = [
        TopicNode(name="Gradient Descent"),
        TopicNode(name="Loss Function"),
    ]
    rels = [
        ConceptRelationship(
            source="Gradient Descent",
            target="Loss Function",
            relationship="prerequisite",
            explanation="Needs loss slope.",
        )
    ]
    ordered = order_topics_by_prerequisites(topics, rels)
    assert [t.name for t in ordered] == ["Loss Function", "Gradient Descent"]


def test_analogy_engine_respects_mechanism_fit() -> None:
    good = suggest_analogy("Gradient Descent", "optimize loss function with learning rate")
    assert good is not None
    assert good.limitations is not None

    weak = suggest_analogy("ISO-8601 Date String", "calendar formatting")
    assert weak is None


def test_compose_notes_adapts_levels_and_null_provider() -> None:
    provider = get_llm_provider()
    assert isinstance(provider, NullLLMProvider)
    assert not provider.is_configured

    nb_beginner = compose_notes(
        "Gradient Descent minimizes error by stepping opposite the slope.",
        learner_level=LearnerLevel.BEGINNER,
        title="GD Intro",
    )
    nb_exam = compose_notes(
        "Gradient Descent minimizes error by stepping opposite the slope.",
        learner_level=LearnerLevel.EXAM_REVISION,
        title="GD Revision",
    )
    assert nb_beginner.learner_level == LearnerLevel.BEGINNER
    assert nb_exam.learner_level == LearnerLevel.EXAM_REVISION
    # Exam revision omits non-essential analogies by design
    assert nb_exam.all_concepts()[0].analogy is None


def test_quality_validator_catches_broken_latex_and_circular_def() -> None:
    bad_nb = Notebook(
        title="Broken Notes",
        subject="Math",
        chapters=[
            Chapter(
                title="Ch 1",
                sections=[
                    Section(
                        heading="Sec 1",
                        concepts=[
                            Concept(
                                name="Entropy",
                                definition="Entropy",
                                explanation="Short",
                                formulas=[Formula(latex=r"\frac{1}{2")],  # unbalanced brace!
                            )
                        ],
                    )
                ],
            )
        ],
    )
    report = validate_notebook(bad_nb)
    assert not report.passed
    codes = {i.code for i in report.issues}
    assert "BROKEN_LATEX_FORMULA" in codes
    assert "CIRCULAR_DEFINITION" in codes
