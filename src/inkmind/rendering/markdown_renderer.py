"""Standalone, human-editable Markdown renderer from canonical InkMind 2.0 Notebook models."""

from __future__ import annotations

from pathlib import Path

from inkmind.schemas.diagram import Diagram
from inkmind.schemas.notebook import Notebook


def render_markdown(
    notebook: Notebook,
    *,
    diagram_dir_rel: str = "diagrams",
    asset_dir_rel: str = "assets",
) -> str:
    """Render a `Notebook` to clean, readable, standalone Markdown with LaTeX formulas & illustrations."""
    lines: list[str] = [
        f"# {notebook.title}",
        "",
    ]
    if notebook.subtitle:
        lines.extend([f"*{notebook.subtitle}*", ""])

    lines.extend([
        f"- **Subject:** {notebook.subject}",
        f"- **Learner Level:** {notebook.learner_level.value.replace('_', ' ').title()}",
        f"- **Theme:** {notebook.theme.value}",
        f"- **Content Density:** {notebook.content_density.value}",
        "",
    ])

    if notebook.prerequisites:
        lines.extend([
            "## Prerequisites",
            "",
            *[f"- {p}" for p in notebook.prerequisites],
            "",
        ])

    if notebook.learning_objectives:
        lines.extend([
            "## Learning Goals",
            "",
            *[f"- {obj}" for obj in notebook.learning_objectives],
            "",
        ])

    for ch_idx, chapter in enumerate(notebook.chapters, start=1):
        lines.extend([f"## Chapter {ch_idx}: {chapter.title}", ""])
        if chapter.overview:
            lines.extend([chapter.overview, ""])

        for section in chapter.sections:
            lines.extend([f"### {section.heading}", ""])
            if section.learning_objective:
                lines.extend([f"> **Goal:** {section.learning_objective}", ""])
            if section.intro:
                lines.extend([section.intro, ""])

            for concept in section.concepts:
                lines.extend([
                    f"#### {concept.name}",
                    "",
                    f"> **Definition:** {concept.definition}",
                    "",
                    concept.explanation_text(),
                    "",
                ])
                if concept.why_it_matters:
                    lines.extend([f"**Why it matters:** {concept.why_it_matters}", ""])

                if concept.generated_asset is not None:
                    asset = concept.generated_asset
                    subj = concept.visual_plan.subject if concept.visual_plan else concept.name
                    if asset.file_path:
                        fname = Path(asset.file_path).name
                        lines.append(f"![{subj}]({asset_dir_rel}/{fname})")
                    else:
                        lines.append(f"> **[Pending AI Illustration — {subj}]**: {asset.metadata.error or asset.status}")
                    if asset.overlay_labels:
                        lines.append(f"- *Handwritten Labels:* {', '.join(asset.overlay_labels)}")
                    if asset.overlay_annotations:
                        lines.append(f"- *Annotations:* {'; '.join(asset.overlay_annotations)}")
                    lines.append("")
                elif concept.visual_plan is not None and concept.visual_plan.priority.value != "none":
                    lines.extend([
                        f"> **Visual Plan ({concept.visual_plan.priority.value}):** {concept.visual_plan.subject} *(style: {concept.visual_plan.style})*",
                        "",
                    ])

                if concept.formulas:
                    for f in concept.formulas:
                        if f.name:
                            lines.append(f"**{f.name}:**")
                        lines.extend(["", "$$", f.latex, "$$", ""])
                        if f.variables:
                            lines.append("Variables:")
                            for sym, meaning in f.variables.items():
                                lines.append(f"- `{sym}`: {meaning}")
                            lines.append("")
                        if f.derivation_note:
                            lines.extend([f"*{f.derivation_note}*", ""])

                if concept.analogy:
                    lines.extend([
                        f"**Analogy ({concept.analogy.domain.replace('_', ' ')}):** {concept.analogy.scenario}",
                        "",
                        f"- *Mapping:* {concept.analogy.mapping}",
                    ])
                    if concept.analogy.limitations:
                        lines.append(f"- *Where it breaks down:* {concept.analogy.limitations}")
                    lines.append("")

                for ex in concept.examples:
                    title_part = f": {ex.title}" if ex.title else ""
                    lines.extend([f"**Example{title_part}**", "", ex.description, ""])
                    if ex.steps:
                        for s_idx, step in enumerate(ex.steps, start=1):
                            lines.append(f"{s_idx}. {step}")
                        lines.append("")
                    if ex.code:
                        lang = ex.language or ""
                        lines.extend([f"```{lang}", ex.code, "```", ""])
                    if ex.result:
                        lines.extend([f"**Result:** {ex.result}", ""])

                if concept.relationships:
                    lines.append("**Concept Relationships:**")
                    for rel in concept.relationships:
                        lines.append(f"- **{rel.target}** (*{rel.relationship.replace('_', ' ')}*): {rel.explanation}")
                    lines.append("")

                if concept.key_takeaway:
                    lines.extend([f"> **Key Takeaway:** {concept.key_takeaway}", ""])

                if concept.margin_note:
                    lines.extend([f"> *Margin Note:* {concept.margin_note}", ""])

                for vis in concept.visuals:
                    if isinstance(vis, Diagram):
                        lines.extend([
                            f"![{vis.title}]({diagram_dir_rel}/{vis.id}.svg)",
                            "",
                        ])
                        if vis.caption:
                            lines.extend([f"*{vis.caption}*", ""])

            for tbl in section.comparison_tables:
                lines.extend([f"**{tbl.title}**", ""])
                lines.append("| " + " | ".join(tbl.headers) + " |")
                lines.append("| " + " | ".join("---" for _ in tbl.headers) + " |")
                for row in tbl.rows:
                    lines.append("| " + " | ".join(row) + " |")
                lines.append("")

            for diag in section.diagrams:
                lines.extend([
                    f"![{diag.title}]({diagram_dir_rel}/{diag.id}.svg)",
                    "",
                ])
                if diag.caption:
                    lines.extend([f"*{diag.caption}*", ""])

            if section.sticky_notes:
                for note in section.sticky_notes:
                    lines.append(f"> **Study Note:** {note}")
                lines.append("")

    if notebook.glossary:
        lines.extend(["## Glossary", ""])
        for term, desc in notebook.glossary.items():
            lines.append(f"- **{term}**: {desc}")
        lines.append("")

    if notebook.sources:
        lines.extend(["## Source References", ""])
        for src in notebook.sources:
            loc = f" (p./slide {src.page_or_slide})" if src.page_or_slide else ""
            sec = f" — {src.section}" if src.section else ""
            lines.append(f"- {src.source_name}{loc}{sec}")
        lines.append("")

    if notebook.uncertainties:
        lines.extend(["## Uncertainties & Extraction Notes", ""])
        for u in notebook.uncertainties:
            lines.append(f"- {u}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def save_markdown(notebook: Notebook, output_path: Path, *, diagram_dir_rel: str = "diagrams") -> Path:
    """Write rendered Markdown to `output_path`."""
    output_path = output_path.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(render_markdown(notebook, diagram_dir_rel=diagram_dir_rel), encoding="utf-8")
    return output_path
