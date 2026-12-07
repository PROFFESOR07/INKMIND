"""Tests for InkMind 2.0 Visual Planner, Paper Composition (Compact vs Descriptive), and 2.0 Themes."""

from __future__ import annotations

import pytest

from inkmind.intelligence import create_visual_plan_for_notebook, validate_notebook
from inkmind.rendering import PRIMARY_V2_THEMES, paginate_notebook, render_notebook
from inkmind.schemas import (
    Chapter,
    Concept,
    ContentDensity,
    CustomThemeSpec,
    Formula,
    IllustrationPriority,
    Notebook,
    PageFlowMode,
    PageLayout,
    PageOrientation,
    PageSize,
    Section,
    ThemeName,
)


def _make_ml_notebook(density: ContentDensity, theme: ThemeName) -> Notebook:
    return Notebook(
        title="Gradient Descent",
        subject="Machine Learning",
        theme=theme,
        content_density=density,
        chapters=[
            Chapter(
                title="Optimization",
                sections=[
                    Section(
                        heading="Descent Step",
                        concepts=[
                            Concept(
                                name="Gradient Descent",
                                definition="Iterative minimization stepping opposite the gradient.",
                                explanation="Measures local slope and adjusts parameters smoothly.",
                                formulas=[Formula(latex=r"\theta_{t+1} = \theta_t - \eta \nabla J(\theta_t)")],
                                key_takeaway="Subtract the scaled gradient.",
                            ),
                            Concept(
                                name="Notation Convention",
                                definition="Subscript t indexes iteration number.",
                                explanation="Standard index notation for discrete updates.",
                            ),
                        ],
                    )
                ],
            )
        ],
    )


def test_visual_planner_classifies_essential_vs_none() -> None:
    nb = _make_ml_notebook(ContentDensity.COMPACT, ThemeName.ACADEMIC_SKETCHBOOK)
    planned_nb, summary = create_visual_plan_for_notebook(nb)
    by_name = {item["concept_name"]: item for item in summary}
    assert by_name["Gradient Descent"]["priority"] == IllustrationPriority.ESSENTIAL.value
    assert by_name["Notation Convention"]["priority"] == IllustrationPriority.NONE.value
    assert planned_nb.all_concepts()[0].visual_plan is not None
    assert planned_nb.all_concepts()[0].visual_plan.image_prompt is not None


@pytest.mark.parametrize("theme", list(PRIMARY_V2_THEMES.keys()))
def test_all_v2_themes_render_compact_and_descriptive(theme: ThemeName) -> None:
    nb_c = _make_ml_notebook(ContentDensity.COMPACT, theme)
    nb_c, _ = create_visual_plan_for_notebook(nb_c)
    bundle_c = render_notebook(nb_c, embed_html_assets=False)
    assert "density-compact" in bundle_c.paged_html
    assert any(b.kind == "spread_pair" for p in bundle_c.pages for b in p.blocks)

    nb_d = _make_ml_notebook(ContentDensity.DESCRIPTIVE, theme)
    nb_d, _ = create_visual_plan_for_notebook(nb_d)
    bundle_d = render_notebook(nb_d, embed_html_assets=False)
    assert "density-descriptive" in bundle_d.paged_html


def test_revision_density_and_custom_theme_orientation() -> None:
    nb = _make_ml_notebook(ContentDensity.REVISION, ThemeName.CUSTOM)
    nb.custom_theme = CustomThemeSpec(
        pen_color="#1E293B",
        highlighter_color="#FDE047",
        paper_pattern="sketch_paper",
        content_density=ContentDensity.REVISION,
        page_orientation=PageOrientation.LANDSCAPE,
    )
    nb.page_layout = PageLayout(page_size=PageSize.A4_PORTRAIT, orientation=PageOrientation.LANDSCAPE)
    assert nb.page_layout.width_mm > nb.page_layout.height_mm

    pages = paginate_notebook(nb)
    assert len(pages) >= 1
    report = validate_notebook(nb, rendered_pages=pages)
    assert report.passed


def test_continuous_page_flow_minimizes_blank_space_by_splitting_topics() -> None:
    long_expl_1 = " ".join(
        [
            "Geography channeled incoming armies between the Himalayas and Thar Desert straight toward the watered Yamuna plain.",
            "Controlling Panipat choked the Grand Trunk trade artery leading south to Delhi so imperial defenders marched out to confront invaders there.",
            "Flat open ground supported massed cavalry maneuvers and artillery batteries without steep mountain obstacles.",
        ]
    )
    long_expl_2 = " ".join(
        [
            "Babur faced vastly larger Lodi columns by lashing seven hundred carts with raw hides into an Araba shield line.",
            "Hidden Ottoman cannons and matchlockmen fired through gaps while fast Tulughma wings swept behind both enemy flanks.",
            "Gunfire startled war elephants back into Lodi troops, turning a three-to-one disadvantage into an overwhelming Mughal triumph.",
            "Ibrahim Lodi died on the field, ending the Delhi Sultanate and founding the Mughal dynasty across Northern India.",
        ]
    )
    long_expl_3 = " ".join(
        [
            "Three decades later Bairam Khan preserved the young Mughal throne against Samrat Hemu's massive elephant vanguard.",
            "When a stray arrow struck Hemu in the eye mid-battle, his army assumed their commander fell and fled in panic.",
            "That decisive reversal restored Mughal authority in Delhi and inaugurated Akbar's long imperial consolidation.",
        ]
    )
    long_expl_4 = " ".join(
        [
            "In January 1761 Ahmad Shah Abdali severed Maratha supply arteries back toward Delhi throughout a bitter winter blockade.",
            "Starvation forced Sadashivrao Bhau into a desperate dawn breakout backed by disciplined modern field artillery.",
            "Mobile camel-mounted zamburak swivel guns blunted early Maratha gains before fresh Afghan reserve cavalry crushed the exhausted center.",
            "Losses among Maratha commanders paused northern expansion for a decade and altered eighteenth-century geopolitics.",
        ]
    )

    def _build(flow: PageFlowMode, min_blank: bool) -> Notebook:
        return Notebook(
            title="Panipat Flow Test",
            subject="History",
            content_density=ContentDensity.COMPACT,
            page_layout=PageLayout(
                content_density=ContentDensity.COMPACT,
                page_flow=flow,
                minimize_blank_space=min_blank,
            ),
            chapters=[
                Chapter(
                    title="Strategy",
                    sections=[
                        Section(heading="1. Geography", concepts=[Concept(name="Funnel", definition="90 km north of Delhi.", explanation=long_expl_1)]),
                        Section(heading="2. First Battle (1526)", concepts=[Concept(name="Araba & Tulughma", definition="Cart barrier plus pincer wrap.", explanation=long_expl_2)]),
                        Section(heading="3. Second Battle (1556)", concepts=[Concept(name="Restoration", definition="Akbar and Bairam Khan halt Hemu.", explanation=long_expl_3)]),
                        Section(heading="4. Third Battle (1761)", concepts=[Concept(name="Attrition & Reserve", definition="Winter siege and zamburak shock.", explanation=long_expl_4)]),
                    ],
                )
            ],
        )

    cont_bundle = render_notebook(_build(PageFlowMode.CONTINUOUS, True), embed_html_assets=False)
    aligned_bundle = render_notebook(_build(PageFlowMode.TOPIC_ALIGNED, False), embed_html_assets=False)

    assert len(cont_bundle.pages) <= len(aligned_bundle.pages)
    assert cont_bundle.pages[0].fill_ratio > aligned_bundle.pages[0].fill_ratio
    assert any(
        b.payload.get("split_role") == "cont"
        for p in cont_bundle.pages
        for b in p.blocks
        if b.kind == "concept_core"
    )
    assert "(cont.)" in cont_bundle.paged_html
