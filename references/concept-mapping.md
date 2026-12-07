# Concept Mapping & Learning Sequence

## Hierarchical Knowledge Model

Organize material as a progressive learning tree:

```text
Subject
 └── Chapter (Cohesive thematic module)
      └── Section (Focused topic)
           └── Concept (Atomic teachable unit)
                ├── Definition
                ├── Explanation (What / Why / How / When)
                ├── Formula(s)
                ├── Analogy (when mechanism matches)
                ├── Worked Example(s)
                ├── Relationships (to neighboring concepts)
                └── Visual Diagram (when purposeful)
```

## Ordering by Prerequisites

Before generating notes, sequence topics topologically so foundational ideas precede dependent topics:
- Example (ML): *Loss Function* & *Derivatives* → *Gradient Descent* → *Learning Rate* → *Local vs. Global Minima* → *SGD* → *Momentum* → *Adam*.
- Example (Circuits): *Faraday's Law* & *Alternating Current* → *Magnetic Flux in Core* → *Primary & Secondary Windings* → *Turns Ratio* → *Losses & Efficiency*.
- Example (Finance): *Shares & Ownership* → *Pre-Money Valuation* → *Investment & Post-Money* → *Equity Dilution* → *Cap Table Math*.

## Semantic Relationship Labels

Use explicit typed relationships (`ConceptRelationship`) and always state *why* two concepts relate:
- `prerequisite` / `depends_on`: Concept A cannot be understood without Concept B.
- `causes` / `enables`: Mechanism A produces or unlocks B.
- `controls` / `controls_step_size`: Parameter A directly governs behavior of B.
- `contrasts_with` / `similar_to`: Highlights subtle distinctions or shared structure.
- `specializes` / `generalizes` / `part_of`: Taxonomic or compositional link.

Do **not** invent artificial connections between unrelated topics just to fill a diagram.
