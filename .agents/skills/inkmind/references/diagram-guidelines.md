# Diagram Selection & Guidelines

Diagrams should clarify relationships or mechanisms that prose alone makes harder to grasp.

## Supported Diagram Types (`generate_diagram`)

| `diagram_type` | When to Use | Example Topics |
| :--- | :--- | :--- |
| `flowchart` | Step-by-step algorithms, decision branches, feedback loops | Gradient descent iteration loop, request lifecycle |
| `process` | Linear or staged transformations | Data pipeline, compilation phases |
| `concept_map` | Directed labeled relationships & prerequisites (`causes`, `controls`) | Loss Function → Gradient → Weight Update |
| `mind_map` | Radial topic overview & revision clusters | Chapter overview of Neural Networks |
| `timeline` | Chronological history or ordered milestones | Evolution of optimizers (GD → SGD → Momentum → Adam) |
| `comparison` | Side-by-side criteria comparison | SGD vs. Adam, Pre-Money vs. Post-Money |
| `math_illustration` | Curves, slopes, minima, parameter sensitivity | Loss landscape $J(\theta)$ with step arrows |
| `annotated_illustration` | Labeled physical/system schematics or structural charts | Transformer core & coils, Cap-table equity split |

## Diagram Design Rules

- Keep node labels short (2–5 words; put detail in `sublabel` or prose).
- Limit dense diagrams to ~6–9 nodes per canvas so text never clips or overlaps.
- Label edges with meaningful verbs (`controls`, `induces`, `updates`, `contrasts with`).
- Always attach a concise `caption` explaining what the learner should notice in the diagram.
