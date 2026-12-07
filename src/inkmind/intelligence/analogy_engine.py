"""Mechanism-grounded analogy engine.

Applies strict pedagogical discipline: analogies are only produced when a real
structural correspondence exists, and always include explicit mappings and
limitations so intuition never replaces technical accuracy.
"""

from __future__ import annotations

from dataclasses import dataclass

from inkmind.schemas.concept import Analogy, EpistemicTag


@dataclass(frozen=True)
class AnalogyPattern:
    keywords: tuple[str, ...]
    domain: str
    scenario: str
    mapping: str
    limitations: str


_MECHANISM_PATTERNS: list[AnalogyPattern] = [
    AnalogyPattern(
        keywords=("gradient descent", "optimization", "loss function", "learning rate", "minimum", "minima"),
        domain="nature",
        scenario="A hiker descending a foggy mountain valley toward the lowest basin",
        mapping=(
            "Your position is the model parameter vector; altitude is the loss function; "
            "feeling the downward slope under your boots is the negative gradient; "
            "and stride length is the learning rate."
        ),
        limitations=(
            "Real loss surfaces live in millions of dimensions with saddle points rather than 3D hills, "
            "and momentum or adaptive optimizers behave differently from pure walking."
        ),
    ),
    AnalogyPattern(
        keywords=("transformer", "induction", "magnetic flux", "winding", "turns ratio", "voltage", "current"),
        domain="engineering",
        scenario="Two coupled bicycle gears connected by an invisible chain of magnetic flux",
        mapping=(
            "The primary gear (primary winding) drives an oscillating magnetic chain (core flux), "
            "which turns the secondary gear (secondary winding). Changing the tooth count ratio "
            "(turns ratio N1/N2) trades rotational speed (voltage) for torque (current) at roughly constant power."
        ),
        limitations=(
            "Transformers require alternating/changing current—DC produces zero changing flux—and "
            "real cores experience copper heating and hysteresis losses unlike ideal gears."
        ),
    ),
    AnalogyPattern(
        keywords=("valuation", "pre-money", "post-money", "dilution", "equity", "cap table", "shares"),
        domain="finance",
        scenario="Baking a larger pizza instead of shrinking existing slices directly",
        mapping=(
            "Pre-money valuation is the value of the original pizza; the investment adds fresh dough "
            "to create a bigger post-money pizza. Existing founders still own the same slice count, "
            "which is now a smaller percentage of the enlarged pie (dilution)."
        ),
        limitations=(
            "Preferred stock liquidation preferences, option pools, and anti-dilution clauses mean "
            "economic payout order differs from simple equal-slice ownership percentages."
        ),
    ),
    AnalogyPattern(
        keywords=("backpropagation", "chain rule", "neural network", "weights", "layer"),
        domain="engineering",
        scenario="A relay team reviewing a slow finish time from finish line back to the starting blocks",
        mapping=(
            "Each runner (layer) checks how sensitive the final race time (loss) was to their handoff "
            "(local derivative) and adjusts their pace accordingly using the chain rule."
        ),
        limitations=(
            "Unlike human teammates communicating verbally, backpropagation passes exact partial "
            "derivatives backwards and can suffer from vanishing or exploding gradients."
        ),
    ),
    AnalogyPattern(
        keywords=("cache", "memory", "latency", "buffer", "throughput"),
        domain="daily_life",
        scenario="Keeping frequently used tools on your workbench instead of walking to the warehouse",
        mapping=(
            "The workbench is fast L1/RAM cache with tight space; the warehouse is slow disk or network "
            "storage; a cache hit saves a trip, while eviction policies decide what leaves the bench."
        ),
        limitations=(
            "Software caches must solve coherence and stale invalidation across concurrent writers, "
            "which physical tool benches rarely face."
        ),
    ),
]


def suggest_analogy(
    concept_name: str,
    explanation_text: str = "",
    *,
    force_if_weak: bool = False,
) -> Analogy | None:
    """Return a mechanism-matched Analogy when a genuine structural correspondence applies.

    Returns `None` instead of forcing an artificial analogy when no authentic match exists.
    """
    haystack = f"{concept_name} {explanation_text}".lower()
    best_pattern: AnalogyPattern | None = None
    best_score = 0

    for pat in _MECHANISM_PATTERNS:
        score = sum(1 for kw in pat.keywords if kw in haystack)
        if score > best_score:
            best_score = score
            best_pattern = pat

    if best_pattern is not None and best_score >= 1:
        return Analogy(
            scenario=best_pattern.scenario,
            domain=best_pattern.domain,
            mapping=best_pattern.mapping,
            limitations=best_pattern.limitations,
            epistemic_status=EpistemicTag.ANALOGY_INTERPRETATION,
        )

    if force_if_weak:
        return Analogy(
            scenario=f"Input-process-output workstation for {concept_name}",
            domain="daily_life",
            mapping=f"Inputs enter the rule set of '{concept_name}' and produce a measurable output state.",
            limitations="High-level structural analogy; rely on the formal definition for edge cases.",
            epistemic_status=EpistemicTag.ANALOGY_INTERPRETATION,
        )

    return None
