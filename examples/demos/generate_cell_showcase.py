"""Generate and validate the Biology — Cell Structure InkMind showcase notebook."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from inkmind.config import InkMindSettings
from inkmind.exporters.exporter import export_notebook
from inkmind.handwriting.profiles import resolve_handwriting_style
from inkmind.imaging.manager import ImageGenerationManager
from inkmind.imaging.providers import get_image_provider
from inkmind.intelligence.note_composer import compose_notes
from inkmind.intelligence.quality import validate_notebook
from inkmind.intelligence.visual_planner import create_visual_plan_for_notebook
from inkmind.rendering.engine import render_notebook
from inkmind.schemas.notebook import Notebook, PageFlowMode, PageLayout, PageSize


def build_cell_structure_demo() -> Notebook:
    """Demo 5: Cell Biology — Eukaryotic Cell Structure & Endomembrane Organelles."""
    cell_sketch = str(ROOT / "examples" / "assets" / "eukaryotic_animal_cell_sketch.jpg")
    data = {
        "id": "demo_cell_structure",
        "title": "Cell Structure — Eukaryotic & Organelle Biology",
        "subtitle": "Membrane compartmentalization, energy transduction, and secretory protein traffic",
        "subject": "Biology",
        "learner_level": "intermediate",
        "note_mode": "comprehensive",
        "theme": "illustrated_science_notebook",
        "content_density": "compact",
        "prerequisites": ["Macromolecules (Lipids & Proteins)", "Diffusion & Osmosis"],
        "learning_objectives": [
            "Explain how membrane-bound organelles overcome diffusion limits and isolate opposing biochemical pathways.",
            "Trace secretory protein synthesis from Rough ER through the Golgi apparatus to vesicle exocytosis.",
            "Contrast eukaryotic compartmentalization against prokaryotic cell organization.",
        ],
        "chapters": [
            {
                "title": "Eukaryotic Architecture & Compartmentalization",
                "overview": "Why larger cells partition chemistry into specialized lipid-bound workshops.",
                "sections": [
                    {
                        "heading": "1. The Eukaryotic Animal Cell Blueprint",
                        "learning_objective": "Map major organelles to their spatial location and functional division of labor.",
                        "concepts": [
                            {
                                "name": "Eukaryotic Compartmentalization",
                                "definition": (
                                    "The organization of cellular DNA, energy conversion, and biosynthesis inside "
                                    "distinct phospholipid-bilayer organelles floating in the cytosol."
                                ),
                                "explanation": {
                                    "what_it_is": (
                                        "Unlike prokaryotes, animal cells house linear chromosomes in a double-membraned "
                                        "nucleus and isolate digestive enzymes inside lysosomes while concentrating oxidative "
                                        "ATP machinery inside folded mitochondrial cristae."
                                    ),
                                    "why_it_exists": (
                                        "Cell volume grows as r³ while surface area grows only as r². Internal membranes "
                                        "restore massive catalytic surface area and prevent acid hydrolases or reactive "
                                        "oxidants from damaging cytosolic proteins."
                                    ),
                                    "how_it_works": (
                                        "Nuclear pores gate mRNA export to ER-bound ribosomes, double membranes hold proton "
                                        "gradients across cristae, and vesicular budding shuttles cargo safely between "
                                        "compartments."
                                    ),
                                },
                                "analogy": {
                                    "scenario": "A specialized craft campus with clean rooms, a vault, and a power plant",
                                    "domain": "architecture",
                                    "mapping": (
                                        "Nucleus = locked blueprint vault; mitochondria = high-output generators; "
                                        "ER/Golgi = assembly line and shipping dock; vesicles = sealed courier crates."
                                    ),
                                    "limitations": (
                                        "Organelles are dynamic and continuously remodel membrane shape rather than acting "
                                        "as rigid stone walls."
                                    ),
                                },
                                "visual_plan": {
                                    "priority": "essential",
                                    "type": "generated_illustration",
                                    "subject": "Hand-inked eukaryotic animal cell cross-section showing organelle layout",
                                    "style": "hand_drawn_scientific",
                                    "aspect_ratio": "4:3",
                                    "labels": [
                                        "Plasma Membrane",
                                        "Nucleus & Nucleolus",
                                        "Rough ER",
                                        "Mitochondria",
                                        "Golgi Apparatus",
                                        "Vesicles",
                                    ],
                                    "annotations": ["Pregenerated archival pen-and-ink cell plate with InkMind labels"],
                                    "placement": "beside_explanation",
                                    "pregenerated_asset_path": cell_sketch,
                                },
                                "key_takeaway": "Internal membranes beat surface-to-volume bottlenecks and prevent chemical cross-talk.",
                                "margin_note": "Remember r^3 vs r^2: internal folds multiply reaction surface!",
                            }
                        ],
                    },
                    {
                        "heading": "2. Energy Conversion & Secretory Protein Flow",
                        "learning_objective": "Connect mitochondrial ATP yield with ER-to-Golgi protein routing.",
                        "concepts": [
                            {
                                "name": "Endomembrane Trafficking & Cristae ATP",
                                "definition": (
                                    "Coordinated ATP production by mitochondrial oxidative phosphorylation paired with "
                                    "directional sorting of membrane and secreted proteins via ER and Golgi cisternae."
                                ),
                                "explanation": (
                                    "Rough ER ribosomes thread nascent polypeptides into the ER lumen for folding and "
                                    "initial glycosylation. Transport vesicles deliver proteins to the cis-Golgi face, "
                                    "where cisternae trim sugars and tag cargo at the trans-Golgi network for lysosomes "
                                    "or secretion—powered continuously by ATP generated along folded mitochondrial cristae."
                                ),
                                "visual_plan": {
                                    "priority": "optional",
                                    "type": "none",
                                    "subject": "Secretory protein pathway illustrated via flowchart diagram below",
                                },
                                "formulas": [
                                    {
                                        "name": "Aerobic Respiration Summary",
                                        "latex": "\\mathrm{C_6H_{12}O_6} + 6\\,\\mathrm{O_2} \\longrightarrow 6\\,\\mathrm{CO_2} + 6\\,\\mathrm{H_2O} + \\sim 30\\text{–}32\\,\\mathrm{ATP}",
                                        "plain_text": "C6H12O6 + 6 O2 -> 6 CO2 + 6 H2O + ~30-32 ATP",
                                        "variables": {
                                            "C_6H_{12}O_6": "Glucose fuel oxidized via glycolysis + TCA cycle",
                                            "O_2": "Terminal electron acceptor on inner mitochondrial membrane",
                                            "ATP": "Energy currency driving active transport & protein folding",
                                        },
                                    }
                                ],
                                "memory_anchors": {
                                    "common_misconceptions": [
                                        "Plant cells contain BOTH chloroplasts AND mitochondria—chloroplasts make sugars, mitochondria still oxidize sugars into ATP.",
                                        "Lysosomes stay at ~pH 4.5-5.0; cytosolic pH (~7.2) inactivates leaked lysosomal enzymes as a built-in safety switch.",
                                    ]
                                },
                                "key_takeaway": "Proteins flow Rough ER → Transport Vesicle → Golgi → Destination, fueled by cristae ATP.",
                            }
                        ],
                        "diagrams": [
                            {
                                "id": "endomembrane_flow",
                                "title": "Secretory Protein Pathway (Cis to Trans)",
                                "diagram_type": "flowchart",
                                "concept": "Endomembrane System",
                                "caption": "Directional vesicular trafficking from ER translation to secreted exocytosis.",
                                "nodes": [
                                    {"id": "n1", "label": "Rough ER\n(Synthesis)", "shape": "rounded"},
                                    {"id": "n2", "label": "COPII Vesicle\n(Cargo Bud)", "shape": "rounded"},
                                    {"id": "n3", "label": "Golgi Cisternae\n(Glycan Sort)", "shape": "rounded"},
                                    {"id": "n4", "label": "Secretory Vesicle\n(Exocytosis)", "shape": "pill"},
                                ],
                                "edges": [
                                    {"source": "n1", "target": "n2", "label": "bud"},
                                    {"source": "n2", "target": "n3", "label": "fuse"},
                                    {"source": "n3", "target": "n4", "label": "sort"},
                                ],
                            }
                        ],
                        "comparison_tables": [
                            {
                                "title": "Prokaryotic vs. Eukaryotic Cell Organization",
                                "headers": ["Feature", "Prokaryotes (Bacteria / Archaea)", "Eukaryotes (Animal / Plant)"],
                                "rows": [
                                    ["DNA Location", "Circular chromosome in nucleoid", "Linear chromosomes inside nucleus"],
                                    ["Membrane Organelles", "Absent (reactions at plasma membrane)", "Nucleus, ER, Golgi, mitochondria"],
                                    ["Ribosome Size", "70S (smaller, cytosolic)", "80S cytosolic; 70S inside mitochondria"],
                                    ["Typical Diameter", "0.5 – 5 μm", "10 – 100 μm"],
                                ],
                            }
                        ],
                        "sticky_notes": [
                            "Quick exam clue: cis-Golgi receives vesicles from the ER; trans-Golgi ships sorted cargo outward."
                        ],
                    },
                ],
            }
        ],
        "glossary": {
            "Cristae": "Deep folds of the inner mitochondrial membrane expanding surface area for ATP synthase.",
            "Glycosylation": "Covalent attachment of sugar chains inside ER and Golgi to target proteins.",
            "Nucleolus": "Dense sub-nuclear region where ribosomal RNA is transcribed and subunits assemble.",
        },
        "sources": [
            {"source_id": "demo_cell", "source_name": "InkMind Biology Showcase Curriculum", "section": "Cell Structure"}
        ],
    }
    return Notebook.model_validate(data)


def main() -> None:
    generated_root = ROOT / "examples" / "generated"
    settings = InkMindSettings(workspace_roots=[ROOT], output_dir=generated_root)
    provider = get_image_provider(settings)
    img_mgr = ImageGenerationManager(provider=provider, settings=settings)

    raw_nb = build_cell_structure_demo()
    nb = compose_notes(structured_notes=raw_nb, theme=raw_nb.theme)
    nb.content_density = raw_nb.content_density
    nb.handwriting_style = resolve_handwriting_style(theme=nb.theme)
    nb.page_layout = PageLayout.model_validate(
        {
            "page_size": PageSize.A4_PORTRAIT.value,
            "content_density": nb.content_density.value,
            "page_flow": PageFlowMode.CONTINUOUS.value,
            "dpi": 200,
        }
    )
    nb, _ = create_visual_plan_for_notebook(nb)
    img_status = img_mgr.populate_notebook_illustrations(nb, enabled=True)

    bundle = render_notebook(
        nb,
        theme=nb.theme,
        page_layout=nb.page_layout,
        content_density=nb.content_density,
        handwriting_style=nb.handwriting_style,
        embed_html_assets=True,
    )
    out_dir = generated_root / "cell_structure"
    exports = export_notebook(
        bundle,
        formats=("pdf", "png", "svg", "html", "markdown"),
        output_dir=out_dir,
        base_name="cell_structure",
        settings=settings,
    )
    report = validate_notebook(
        bundle.notebook,
        rendered_pages=bundle.pages,
        rendered_html=bundle.interactive_html,
        export_paths=exports,
    )
    print(f"=== cell_structure ({nb.theme.value}, {nb.content_density.value}) ===")
    print(f"Pages: {len(bundle.pages)} | Fill ratios: {[p.to_metadata()['fill_ratio'] for p in bundle.pages]}")
    print(f"Image status: {img_status}")
    print(report.summary)
    if not report.passed:
        for issue in report.issues:
            print(f"  ISSUE [{issue.severity.value}] {issue.code}: {issue.message}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
