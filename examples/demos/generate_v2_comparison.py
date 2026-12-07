"""Generate InkMind 2.0 Gradient Descent comparison demos:
- Version A: Compact + Academic Sketchbook
- Version B: Descriptive + Illustrated Science Notebook

Demonstrates authentic paper composition, density differences, handwriting kinematics,
visual planning, and transparent handling when no AI image provider is configured.
"""

from __future__ import annotations

import os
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
from inkmind.schemas.notebook import Notebook, PageLayout, PageSize, ThemeName
from inkmind.schemas.visual import ContentDensity


def build_compact_academic_notebook() -> Notebook:
    """Version A: Compact density + Academic Sketchbook theme."""
    data = {
        "id": "gd_v2_compact",
        "title": "Gradient Descent — Study Notes",
        "subtitle": "Core optimization intuition, update rule, and variant trade-offs",
        "subject": "Machine Learning",
        "learner_level": "intermediate",
        "note_mode": "concise",
        "theme": "academic_sketchbook",
        "content_density": "compact",
        "prerequisites": ["Derivatives", "Loss Functions"],
        "learning_objectives": [
            "Compute parameter updates opposite to the loss gradient.",
            "Choose safe learning rates and compare SGD, Momentum, and Adam.",
        ],
        "chapters": [
            {
                "title": "Gradient Descent Essentials",
                "sections": [
                    {
                        "heading": "1. How Gradient Descent Minimizes Loss",
                        "concepts": [
                            {
                                "name": "Gradient Descent",
                                "definition": "Iterative first-order optimization that steps parameters opposite to the loss gradient.",
                                "explanation": (
                                    "At each iteration, measure the uphill slope ∇J(θ) and step downhill by η∇J(θ). "
                                    "Closed-form zeroing fails for neural nets with millions of parameters, so repeated small steps are essential."
                                ),
                                "why_it_matters": "Powers nearly all modern neural network training.",
                                "margin_note": "Gradient points UPHILL — subtract it!",
                                "visual_plan": {
                                    "priority": "essential",
                                    "type": "generated_illustration",
                                    "subject": "A ball rolling step-by-step down a curved valley loss landscape toward a minimum",
                                    "style": "pencil_sketch",
                                    "aspect_ratio": "4:3",
                                    "labels": ["Loss J(θ)", "Parameters θ", "Minimum θ*"],
                                    "annotations": ["Direction of descent: -η∇J(θ)"],
                                    "placement": "beside_explanation",
                                },
                                "formulas": [
                                    {
                                        "name": "Update Rule",
                                        "latex": "\\theta_{t+1} = \\theta_t - \\eta \\nabla_{\\theta} J(\\theta_t)",
                                        "plain_text": "θ_{t+1} = θ_t - η ∇J(θ_t)",
                                        "variables": {"θ_t": "Weights", "η": "Learning rate", "∇J": "Slope"},
                                    }
                                ],
                                "analogy": {
                                    "scenario": "A ball rolling down a foggy hillside toward the lowest basin",
                                    "domain": "nature",
                                    "mapping": "Altitude = loss; ground slope = gradient; stride length = learning rate.",
                                    "limitations": "Real loss landscapes contain high-dimensional saddle points, unlike 3D terrain.",
                                },
                                "examples": [
                                    {
                                        "title": "Minimizing J(θ) = θ²",
                                        "kind": "numerical",
                                        "description": "Start θ₀ = 4.0, η = 0.25, dJ/dθ = 2θ.",
                                        "steps": [
                                            "θ₁ = 4.0 - 0.25(8.0) = 2.0",
                                            "θ₂ = 2.0 - 0.25(4.0) = 1.0",
                                            "θ₃ = 1.0 - 0.25(2.0) = 0.5",
                                        ],
                                        "result": "Loss falls 16 → 4 → 1 → 0.25.",
                                    }
                                ],
                                "relationships": [
                                    {"target": "Learning Rate", "relationship": "controls_step_size", "explanation": "Governs step stability vs speed."}
                                ],
                                "key_takeaway": "Step opposite the slope, scaled by η.",
                            }
                        ],
                        "comparison_tables": [
                            {
                                "title": "Optimizer Quick Comparison",
                                "headers": ["Method", "Gradient", "Strength", "Caveat"],
                                "rows": [
                                    ["Batch GD", "Full dataset", "Exact slope", "Slow per epoch"],
                                    ["SGD", "Mini-batch", "Fast + escapes shallow basins", "Noisy updates"],
                                    ["Momentum", "EMA velocity", "Cuts canyon oscillation", "Adds β hyperparameter"],
                                    ["Adam", "1st + 2nd moments", "Adaptive step size", "Use AdamW for weight decay"],
                                ],
                            }
                        ],
                        "sticky_notes": [
                            "If loss jumps to NaN by step 2, reduce learning rate η by 10x first!"
                        ],
                    }
                ],
            }
        ],
        "glossary": {
            "Gradient ∇J(θ)": "Vector of partial derivatives pointing toward steepest ascent.",
            "Learning Rate η": "Step-size multiplier controlling update magnitude.",
        },
        "sources": [
            {"source_id": "demo_v2_a", "source_name": "examples/sample_input.md", "page_or_slide": 1}
        ],
    }
    return Notebook.model_validate(data)


def build_descriptive_science_notebook() -> Notebook:
    """Version B: Descriptive density + Illustrated Science Notebook theme."""
    data = {
        "id": "gd_v2_descriptive",
        "title": "Gradient Descent — Deep Visual Guide",
        "subtitle": "Detailed mathematical intuition, loss geometry, stability regimes, and modern optimizers",
        "subject": "Machine Learning",
        "learner_level": "intermediate",
        "note_mode": "comprehensive",
        "theme": "illustrated_science_notebook",
        "content_density": "descriptive",
        "prerequisites": ["Multivariable Calculus (Partial Derivatives)", "Differentiable Loss Functions"],
        "learning_objectives": [
            "Derive why the negative gradient gives the steepest local descent direction.",
            "Diagnose under-stepping, oscillation, and divergence caused by mis-tuned learning rates.",
            "Distinguish local minima from high-dimensional saddle points and plateaus.",
            "Trace how SGD, Momentum, and Adam adapt classical gradient descent for deep networks.",
        ],
        "chapters": [
            {
                "title": "Foundations of First-Order Optimization",
                "overview": "How iterative calculus turns model prediction errors into convergent parameter updates.",
                "sections": [
                    {
                        "heading": "1. The Geometry of Steepest Descent",
                        "learning_objective": "Understand the directional derivative and the parameter update law.",
                        "concepts": [
                            {
                                "name": "Gradient Descent",
                                "definition": "An iterative first-order optimization algorithm that updates model parameters in the direction opposite to the gradient of an objective function.",
                                "explanation": {
                                    "what_it_is": "Consider a differentiable loss J(θ) measuring mismatch between model predictions and targets. By Taylor expansion, J(θ + Δθ) ≈ J(θ) + ∇J(θ)ᵀΔθ.",
                                    "why_it_exists": "Setting ∇J(θ) = 0 analytically works for small linear regression problems, but deep neural networks contain millions of coupled non-linear weights.",
                                    "how_it_works": "The inner product ∇J(θ)ᵀΔθ is most negative when Δθ points directly opposite to ∇J(θ). Scaling that unit direction by learning rate η yields Δθ = -η∇J(θ).",
                                    "when_used": "Training differentiable parametric models from logistic regression to large transformers.",
                                },
                                "why_it_matters": "Understanding the Taylor intuition immediately explains why too large an η breaks the linear approximation and causes divergence.",
                                "margin_note": "Linear Taylor approx only holds for small steps!",
                                "visual_plan": {
                                    "priority": "essential",
                                    "type": "generated_illustration",
                                    "subject": "Detailed scientific cross-section of a curved non-convex loss valley showing a rolling sphere, tangent slope arrows, and descent path to a minimum",
                                    "style": "colored_pencil",
                                    "aspect_ratio": "16:9",
                                    "labels": ["Loss J(θ)", "Tangent Slope ∇J(θ)", "Step -η∇J(θ)", "Local vs Global Minimum"],
                                    "annotations": [
                                        "Linear slope trust region holds only when η is sufficiently small",
                                        "Zero gradient occurs at minima AND saddle points",
                                    ],
                                    "placement": "below_explanation",
                                },
                                "formulas": [
                                    {
                                        "name": "First-Order Taylor Descent Justification",
                                        "latex": "\\theta_{t+1} = \\theta_t - \\eta \\nabla_{\\theta} J(\\theta_t)",
                                        "plain_text": "θ_{t+1} = θ_t - η ∇J(θ_t)",
                                        "variables": {
                                            "θ_t": "Parameter vector at iteration t",
                                            "η": "Scalar learning rate (> 0)",
                                            "∇J(θ_t)": "Gradient vector of partial derivatives",
                                        },
                                        "derivation_note": "For small η, J(θ_{t+1}) ≈ J(θ_t) - η ||∇J(θ_t)||² ≤ J(θ_t).",
                                    }
                                ],
                                "analogy": {
                                    "scenario": "A surveyor walking down a mist-covered mountain valley using only an altimeter and boot slope",
                                    "domain": "nature",
                                    "mapping": "Elevation represents loss J(θ); East-North coordinates represent weights; steepest uphill tilt under your boots is ∇J(θ); your stride length is η.",
                                    "limitations": "High-dimensional neural networks live in millions of axes dominated by saddle points rather than isolated 3D basins, and momentum/Adam add memory across steps.",
                                },
                                "examples": [
                                    {
                                        "title": "Convergent vs. Overshooting Learning Rate on J(θ) = θ²",
                                        "kind": "numerical",
                                        "description": "Compare stable η = 0.25 against excessive η = 1.1 starting from θ₀ = 4.0 (gradient = 2θ).",
                                        "steps": [
                                            "Stable (η = 0.25): θ₁ = 4.0 - 0.25(8.0) = 2.0 → θ₂ = 1.0 → θ₃ = 0.5 (loss drops smoothly 16 → 0.25)",
                                            "Critical boundary (η = 1.0): θ₁ = 4.0 - 1.0(8.0) = -4.0 → θ₂ = +4.0 (oscillates forever at loss 16)",
                                            "Divergent (η = 1.1): θ₁ = 4.0 - 1.1(8.0) = -4.8 → θ₂ = +5.76 (loss explodes 16 → 23.04 → 33.18)",
                                        ],
                                        "result": "Stability for quadratic curvature L requires η < 2 / L (here L = 2 ⇒ η < 1.0).",
                                    }
                                ],
                                "relationships": [
                                    {"target": "Learning Rate", "relationship": "controls_step_size", "explanation": "Bounds whether the Taylor approximation remains valid across steps."},
                                    {"target": "Adam", "relationship": "generalizes", "explanation": "Adaptively rescales η per parameter using gradient history."},
                                ],
                                "key_takeaway": "Gradient descent trusts a local linear slope; step size η decides whether that trust converges or explodes.",
                            }
                        ],
                    },
                    {
                        "heading": "2. Saddle Points, Mini-Batch Noise & Adaptive Optimizers",
                        "learning_objective": "Compare Batch GD, SGD, Momentum, and Adam under non-convex curvature.",
                        "concepts": [
                            {
                                "name": "Learning Rate & Non-Convex Regimes",
                                "definition": "The interplay between step-size scheduling, stochastic mini-batch variance, and saddle-point geometry in high-dimensional optimization.",
                                "explanation": {
                                    "what_it_is": "In high dimensions, zero-gradient stationary points are overwhelmingly saddle points—curving upward in some directions and downward in others.",
                                    "why_it_exists": "Evaluating exact full-dataset gradients scales poorly and stalls on symmetric plateaus; stochastic and adaptive updates break symmetry.",
                                    "how_it_works": "SGD averages gradients over small batches (injecting helpful escape noise). Momentum adds exponential velocity across consistent slopes. Adam tracks both mean and uncentered variance per parameter.",
                                },
                                "visual_plan": {
                                    "priority": "helpful",
                                    "type": "generated_illustration",
                                    "subject": "Side-by-side notebook sketch comparing sluggish zig-zagging vanilla descent in a steep ravine against smooth accelerated momentum trajectory",
                                    "style": "colored_pencil",
                                    "aspect_ratio": "4:3",
                                    "labels": ["Vanilla GD Zig-Zag", "Momentum Velocity", "Ravine Walls"],
                                    "annotations": ["Momentum damps orthogonal oscillation"],
                                    "placement": "beside_explanation",
                                },
                                "memory_anchors": {
                                    "common_misconceptions": [
                                        "A near-zero training gradient does not imply a poor local minimum—it frequently signals a saddle plateau.",
                                        "Higher learning rate early can act as implicit regularization, while cosine decay settles cleanly at the end.",
                                    ],
                                    "confused_terms": [
                                        {
                                            "term_a": "Momentum",
                                            "term_b": "Adam",
                                            "distinction": "Momentum applies a uniform scalar learning rate to an accumulated velocity vector; Adam normalizes each coordinate by its RMS gradient magnitude.",
                                        }
                                    ],
                                },
                                "key_takeaway": "Combine stochastic noise (SGD) or adaptive curvature scaling (Adam/AdamW) with learning-rate decay.",
                            }
                        ],
                        "comparison_tables": [
                            {
                                "title": "Detailed Comparison of First-Order Optimizers",
                                "headers": ["Optimizer", "Memory Overhead", "Ravine Behavior", "Typical Use Case"],
                                "rows": [
                                    ["Batch GD", "O(1) params", "Slow, deterministic zig-zag", "Small convex problems"],
                                    ["Mini-batch SGD", "O(1) params", "Noisy; escapes shallow traps", "Vision CNNs with cosine schedule"],
                                    ["SGD + Momentum", "1× velocity buffer", "Smooths transverse oscillation", "ResNets, classic deep models"],
                                    ["Adam / AdamW", "2× moment buffers", "Fast early progress per coordinate", "Transformers, NLP, rapid prototyping"],
                                ],
                            }
                        ],
                        "sticky_notes": [
                            "Rule of thumb: warmup η linearly for the first 3-5% of steps in Transformers, then cosine decay."
                        ],
                    },
                ],
            }
        ],
        "glossary": {
            "Gradient ∇J(θ)": "Vector of partial derivatives pointing in the direction of steepest ascent.",
            "Learning Rate η": "Hyperparameter controlling step length along the negative gradient.",
            "Saddle Point": "Zero-gradient point that is a minimum along some axes and a maximum along others.",
            "Lipchitz Curvature L": "Upper bound on second derivative controlling maximum stable step size η < 2/L.",
        },
        "sources": [
            {"source_id": "demo_v2_b", "source_name": "examples/sample_input.md", "page_or_slide": 1, "section": "Gradient Descent"}
        ],
    }
    return Notebook.model_validate(data)


def main() -> None:
    generated_root = ROOT / "examples" / "generated"
    settings = InkMindSettings(workspace_roots=[ROOT], output_dir=generated_root)
    provider = get_image_provider(settings)
    img_mgr = ImageGenerationManager(provider=provider, settings=settings)

    print(f"Configured Image Provider: {provider.name} (mode={provider.mode.value})")

    versions = [
        ("gradient_descent_v2_compact", build_compact_academic_notebook()),
        ("gradient_descent_v2_descriptive", build_descriptive_science_notebook()),
    ]

    for folder_name, raw_nb in versions:
        nb = compose_notes(structured_notes=raw_nb, theme=raw_nb.theme)
        nb.content_density = raw_nb.content_density
        nb.handwriting_style = resolve_handwriting_style(theme=nb.theme)
        nb.page_layout = PageLayout.model_validate(
            {
                "page_size": PageSize.A4_PORTRAIT.value,
                "content_density": nb.content_density.value,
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
            rendered_pages=bundle.pages,
            rendered_html=bundle.interactive_html,
            export_paths=exports,
        )
        print(f"\n=== {folder_name} ({nb.theme.value}, {nb.content_density.value}) ===")
        print(f"Pages: {len(bundle.pages)} | Fill ratios: {[p.to_metadata()['fill_ratio'] for p in bundle.pages]}")
        print(f"Image status: {img_status}")
        print(report.summary)
        for fmt, val in exports.items():
            print(f"  {fmt}: {val}")
        if not report.passed:
            for issue in report.issues:
                print(f"  ISSUE [{issue.severity.value}] {issue.code}: {issue.message}")
            raise SystemExit(1)


if __name__ == "__main__":
    main()
