"""Generate and validate all three InkMind demonstration notebooks across 5 output formats."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from inkmind.config import InkMindSettings
from inkmind.exporters.exporter import export_notebook
from inkmind.intelligence.note_composer import compose_notes
from inkmind.intelligence.quality import validate_notebook
from inkmind.rendering.engine import render_notebook
from inkmind.schemas.notebook import Notebook


def build_transformer_demo() -> Notebook:
    """Demo 2: Electrical Engineering — Transformer Working Principle."""
    data = {
        "id": "demo_transformer",
        "title": "Transformer Working Principle",
        "subtitle": "Mutual electromagnetic induction, turns ratio, and power transmission",
        "subject": "Electrical Engineering",
        "learner_level": "intermediate",
        "note_mode": "comprehensive",
        "theme": "engineering_notes",
        "prerequisites": ["Faraday's Law of Electromagnetic Induction", "Alternating Current (AC)"],
        "learning_objectives": [
            "Explain how an alternating magnetic flux transfers electrical energy without physical contact.",
            "Calculate primary/secondary voltages and currents from the turns ratio N₁/N₂.",
            "Distinguish ideal transformer equations from practical core and copper losses."
        ],
        "chapters": [
            {
                "title": "Electromagnetic Induction & Core Physics",
                "overview": "How a laminated ferromagnetic core links primary input power to a secondary load.",
                "sections": [
                    {
                        "heading": "Mutual Induction & Windings",
                        "learning_objective": "Trace energy from primary AC source through core flux to secondary EMF.",
                        "concepts": [
                            {
                                "name": "Mutual Electromagnetic Induction",
                                "definition": "The generation of an electromotive force (EMF) in a secondary coil caused by a time-varying magnetic flux created by current in a nearby primary coil.",
                                "explanation": {
                                    "what_it_is": "An AC voltage across the primary winding drives alternating current, producing a changing magnetic flux Φ(t) guided by a high-permeability laminated iron core through the secondary winding.",
                                    "why_it_exists": "High-voltage transmission minimizes I²R line heat losses over long distances, while homes need safe low voltages—transformers convert between voltage levels efficiently.",
                                    "how_it_works": "Because Φ(t) oscillates continuously under AC, Faraday's law induces EMF proportional to the number of turns in each coil. Pure DC produces constant flux (dΦ/dt = 0), so no steady voltage transforms.",
                                    "when_used": "AC power grids, chargers, isolation circuits, and impedance matching."
                                },
                                "why_it_matters": "Without transformers, long-distance AC power distribution would waste massive energy as heat.",
                                "analogy": {
                                    "scenario": "Two coupled bicycle gears linked by a shared chain of magnetic flux",
                                    "domain": "engineering",
                                    "mapping": "Primary winding turns correspond to driving gear teeth; secondary turns correspond to driven gear teeth; voltage acts like rotational speed while current acts like torque.",
                                    "limitations": "Unlike mechanical chains, magnetic coupling only transfers energy while flux is changing (AC), and real iron cores dissipate eddy-current and hysteresis heat."
                                },
                                "formulas": [
                                    {
                                        "name": "Faraday's Induced EMF Law",
                                        "latex": "e = -N \\frac{d\\Phi}{dt}",
                                        "plain_text": "e = -N (dΦ / dt)",
                                        "variables": {
                                            "e": "Induced EMF (Volts)",
                                            "N": "Number of coil turns",
                                            "dΦ/dt": "Rate of magnetic flux change (Wb/s)"
                                        },
                                        "derivation_note": "If dΦ/dt = 0 (steady DC), induced EMF drops to zero."
                                    }
                                ],
                                "relationships": [
                                    {
                                        "target": "Turns Ratio",
                                        "relationship": "enables",
                                        "explanation": "Sharing the same core flux dΦ/dt makes induced voltage proportional to coil turn count."
                                    }
                                ],
                                "key_takeaway": "Changing flux links the coils—no AC change means no transformation.",
                                "margin_note": "Never connect a DC battery to an AC power transformer!"
                            }
                        ],
                        "diagrams": [
                            {
                                "id": "transformer_schematic",
                                "title": "Annotated Transformer Core & Windings",
                                "diagram_type": "annotated_illustration",
                                "concept": "Transformer Working Principle",
                                "caption": "Primary AC excites flux Φ(t) inside the laminated core, inducing Vₛ across secondary turns Nₛ.",
                                "parameters": {"preset": "electrical_transformer"}
                            }
                        ]
                    },
                    {
                        "heading": "Turns Ratio, Current Scaling & Applications",
                        "learning_objective": "Solve voltage/current turns-ratio problems and classify step-up vs step-down.",
                        "concepts": [
                            {
                                "name": "Turns Ratio & Power Conservation",
                                "definition": "The ratio of primary turns Nₚ to secondary turns Nₛ that sets voltage transformation while inversely scaling current in an ideal transformer.",
                                "explanation": {
                                    "what_it_is": "Because the same flux threads both windings, Vₚ / Vₛ equals Nₚ / Nₛ. By conservation of energy (P_in ≈ P_out), stepping voltage up steps current down proportionally.",
                                    "why_it_exists": "Lets engineers trade high current for high voltage before sending power across miles of wire.",
                                    "how_it_works": "If Nₛ > Nₚ, it is a step-up transformer (higher Vₛ, lower Iₛ). If Nₛ < Nₚ, it is a step-down transformer (lower Vₛ, higher Iₛ).",
                                    "when_used": "Substation step-up (11 kV → 220 kV) and neighborhood step-down (11 kV → 230 V)."
                                },
                                "formulas": [
                                    {
                                        "name": "Ideal Transformer Voltage & Current Ratio",
                                        "latex": "\\frac{V_p}{V_s} = \\frac{N_p}{N_s} = \\frac{I_s}{I_p}",
                                        "plain_text": "V_p / V_s = N_p / N_s = I_s / I_p",
                                        "variables": {
                                            "V_p, V_s": "Primary & secondary RMS voltages",
                                            "N_p, N_s": "Primary & secondary turn counts",
                                            "I_p, I_s": "Primary & secondary currents"
                                        }
                                    }
                                ],
                                "examples": [
                                    {
                                        "title": "240 V to 12 V Step-Down Adapter",
                                        "kind": "numerical",
                                        "description": "A charger steps 240 V mains down to 12 V using Nₚ = 1,000 primary turns supplying a 2.0 A load.",
                                        "steps": [
                                            "Turns ratio: Nₛ = Nₚ × (Vₛ / Vₚ) = 1000 × (12 / 240) = 50 turns",
                                            "Ideal output power: P = Vₛ × Iₛ = 12 V × 2.0 A = 24 W",
                                            "Primary current: Iₚ = Iₛ × (Nₛ / Nₚ) = 2.0 × (50 / 1000) = 0.10 A"
                                        ],
                                        "result": "50 secondary turns draw only 0.10 A from mains to supply 2.0 A at 12 V."
                                    }
                                ],
                                "key_takeaway": "Voltage scales directly with turns; current scales inversely so power stays balanced."
                            }
                        ],
                        "comparison_tables": [
                            {
                                "title": "Step-Up vs. Step-Down Transformers",
                                "headers": ["Property", "Step-Up (Nₛ > Nₚ)", "Step-Down (Nₛ < Nₚ)"],
                                "rows": [
                                    ["Voltage", "Vₛ > Vₚ", "Vₛ < Vₚ"],
                                    ["Current", "Iₛ < Iₚ", "Iₛ > Iₚ"],
                                    ["Primary Application", "Power plant → HV transmission lines", "Pole/pad distribution → wall outlets"]
                                ]
                            }
                        ]
                    }
                ]
            }
        ],
        "glossary": {
            "Magnetic Flux Φ": "Total magnetic field passing through a core cross-section (Webers).",
            "Eddy Currents": "Circulating currents induced inside solid metal cores; reduced by laminating thin sheets."
        },
        "sources": [
            {"source_id": "demo_2", "source_name": "InkMind Engineering Demo Curriculum", "section": "Transformers"}
        ]
    }
    return Notebook.model_validate(data)


def build_startup_valuation_demo() -> Notebook:
    """Demo 3: Finance — Startup Valuation & Equity Dilution."""
    data = {
        "id": "demo_startup_valuation",
        "title": "Startup Valuation & Cap Tables",
        "subtitle": "Pre-money, post-money, equity dilution, and founder-investor ownership math",
        "subject": "Finance & Venture Capital",
        "learner_level": "beginner",
        "note_mode": "comprehensive",
        "theme": "whiteboard_classroom",
        "prerequisites": ["Basic Percentages & Share Counts"],
        "learning_objectives": [
            "Compute post-money valuation and investor ownership accurately from pre-money terms.",
            "Understand why dilution shrinks ownership percentage without necessarily shrinking dollar wealth.",
            "Build and verify a simple post-seed capitalization (cap) table."
        ],
        "chapters": [
            {
                "title": "Valuation Mechanics & Dilution",
                "overview": "How startup equity rounds price new shares and reshape ownership.",
                "sections": [
                    {
                        "heading": "Pre-Money vs. Post-Money Valuation",
                        "learning_objective": "Distinguish company value before cash arrives from value immediately after.",
                        "concepts": [
                            {
                                "name": "Pre-Money & Post-Money Valuation",
                                "definition": "Pre-money valuation is the agreed value of a startup before new investment cash arrives; post-money valuation adds the new investment cash to the pre-money value.",
                                "explanation": {
                                    "what_it_is": "When investors put fresh cash into a company, that cash sits on the company's balance sheet—raising total company value immediately.",
                                    "why_it_exists": "Founders and investors need an unambiguous anchor to calculate what percentage of the company a check buys.",
                                    "how_it_works": "Add investment amount I to Pre-Money P to get Post-Money M. Investor percentage equals I / M, and existing founders keep P / M.",
                                    "when_used": "Pricing priced equity rounds (Seed, Series A, etc.) and converting SAFEs."
                                },
                                "why_it_matters": "Confusing '$1M on a $4M pre-money' with '$4M post-money' shifts founder dilution by 5 percentage points!",
                                "formulas": [
                                    {
                                        "name": "Post-Money & Investor Ownership",
                                        "latex": "V_{\\text{post}} = V_{\\text{pre}} + I, \\qquad \\text{Investor \\%} = \\frac{I}{V_{\\text{post}}}",
                                        "plain_text": "V_post = V_pre + I;   Investor % = I / V_post",
                                        "variables": {
                                            "V_pre": "Pre-money valuation",
                                            "I": "New capital invested",
                                            "V_post": "Post-money valuation"
                                        }
                                    }
                                ],
                                "relationships": [
                                    {
                                        "target": "Equity Dilution",
                                        "relationship": "causes",
                                        "explanation": "Issuing new shares to investors expands the total share count, reducing existing percentage ownership."
                                    }
                                ],
                                "key_takeaway": "Always divide the check size by POST-money valuation, never pre-money.",
                                "margin_note": "Ask term-sheet writers: is that valuation PRE or POST?!"
                            }
                        ]
                    },
                    {
                        "heading": "Equity Dilution & Cap Table Walkthrough",
                        "learning_objective": "Trace how issuing new shares dilutes founders while preserving share value.",
                        "concepts": [
                            {
                                "name": "Equity Dilution",
                                "definition": "The reduction in existing shareholders' percentage ownership when a company issues new shares in a financing round or option pool expansion.",
                                "explanation": {
                                    "what_it_is": "Founders hold the exact same share count before and after the round, while new investor shares increase the denominator.",
                                    "why_it_exists": "Raising capital to hire engineers, build product, and capture market share can make an 80% slice worth far more than 100% of a stalled business.",
                                    "how_it_works": "Compute price per share PPS = V_pre / Existing Shares, then issue New Shares = Investment / PPS.",
                                    "when_used": "Every priced round, employee option pool creation, or SAFE conversion."
                                },
                                "analogy": {
                                    "scenario": "Baking a bigger pizza rather than cutting away your existing slices",
                                    "domain": "finance",
                                    "mapping": "Your original 4M-dollar pizza gets $1M of fresh dough added on the side to form a $5M pizza. Your slice still has $4M of pizza, even though it now represents 80% of the larger pie instead of 100%.",
                                    "limitations": "Preferred shares often include 1x liquidation preferences and protective provisions, meaning exit payouts at low valuations do not split strictly pro-rata."
                                },
                                "examples": [
                                    {
                                        "title": "Seed Round Cap Table Calculation",
                                        "kind": "numerical",
                                        "description": "Two co-founders own 1,000,000 shares total (500,000 each) and raise $1,000,000 at a $4,000,000 pre-money valuation.",
                                        "steps": [
                                            "Post-money valuation = $4,000,000 + $1,000,000 = $5,000,000",
                                            "Price per share (PPS) = $4,000,000 / 1,000,000 = $4.00 per share",
                                            "New investor shares issued = $1,000,000 / $4.00 = 250,000 shares",
                                            "Total post-round shares = 1,250,000 → Investor owns 250k / 1.25M = 20%; each founder owns 500k / 1.25M = 40%"
                                        ],
                                        "result": "Each founder's stake drops from 50% to 40%, still valued at $2.0M per founder ($4.0M × 50% = $5.0M × 40%)."
                                    }
                                ],
                                "key_takeaway": "Good dilution trades a smaller percentage for faster growth of total pie value."
                            }
                        ],
                        "diagrams": [
                            {
                                "id": "equity_dilution_diagram",
                                "title": "Pre-Money to Post-Money Ownership Split",
                                "diagram_type": "annotated_illustration",
                                "concept": "Equity Dilution",
                                "caption": "Issuing 250,000 new shares dilutes founders from 100% to 80% while keeping their stake worth $4M.",
                                "parameters": {"preset": "equity_dilution"}
                            }
                        ],
                        "comparison_tables": [
                            {
                                "title": "Post-Seed Cap Table ($1M raised at $4M Pre-Money)",
                                "headers": ["Shareholder", "Shares", "Ownership %", "Implied Paper Value"],
                                "rows": [
                                    ["Founder A", "500,000", "40.0%", "$2,000,000"],
                                    ["Founder B", "500,000", "40.0%", "$2,000,000"],
                                    ["Seed Investor", "250,000", "20.0%", "$1,000,000"],
                                    ["Total (Post-Money)", "1,250,000", "100.0%", "$5,000,000"]
                                ]
                            }
                        ],
                        "sticky_notes": [
                            "Watch the option pool shuffle: investors often ask for an unallocated ESOP pool INSIDE the pre-money valuation!"
                        ]
                    }
                ]
            }
        ],
        "glossary": {
            "Cap Table": "Ledger listing every shareholder's share counts, classes, and ownership percentages.",
            "PPS (Price Per Share)": "Pre-money valuation divided by fully diluted pre-round shares."
        },
        "sources": [
            {"source_id": "demo_3", "source_name": "InkMind Finance Demo Curriculum", "section": "Startup Valuation"}
        ]
    }
    return Notebook.model_validate(data)


def main() -> None:
    generated_root = ROOT / "examples" / "generated"
    settings = InkMindSettings(workspace_roots=[ROOT], output_dir=generated_root)

    sample_json_path = ROOT / "examples" / "sample_notes.json"
    demo1 = Notebook.model_validate_json(sample_json_path.read_text(encoding="utf-8"))
    demo2 = build_transformer_demo()
    demo3 = build_startup_valuation_demo()

    demos = [
        ("gradient_descent", demo1),
        ("transformer_working_principle", demo2),
        ("startup_valuation", demo3),
    ]

    for folder_name, raw_nb in demos:
        nb = compose_notes(structured_notes=raw_nb, theme=raw_nb.theme)
        bundle = render_notebook(nb, embed_html_assets=True)
        out_dir = generated_root / folder_name
        exports = export_notebook(
            bundle,
            formats=("pdf", "png", "svg", "html", "markdown"),
            output_dir=out_dir,
            base_name=folder_name,
            settings=settings,
        )
        report = validate_notebook(
            bundle.notebook,
            rendered_pages=bundle.metadata.get("pages"),
            rendered_html=bundle.interactive_html,
            export_paths=exports,
        )
        print(f"=== {folder_name} ({nb.theme.value}) ===")
        print(report.summary)
        for fmt, val in exports.items():
            print(f"  {fmt}: {val}")
        if not report.passed:
            for issue in report.issues:
                print(f"  ISSUE [{issue.severity.value}] {issue.code}: {issue.message}")
            raise SystemExit(1)


if __name__ == "__main__":
    main()
