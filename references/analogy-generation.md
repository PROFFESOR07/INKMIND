# Analogy Generation Guidelines

A great analogy transfers structural intuition rapidly; a forced analogy creates misconceptions.

## Selection Criteria

Create an `Analogy` ONLY when:
1. The target concept has an abstract mechanism (feedback loop, trade-off, ratio, accumulation, decay, bottleneck, dilution).
2. Elements of the real-world scenario map 1-to-1 onto technical variables or parts of the mechanism.

If a concept is already concrete (e.g., syntax of a file format or a historical date), omit the analogy rather than forcing one.

## Required Structure (`Analogy` schema)

1. **`scenario`**: Concrete everyday situation (e.g., "A hiker descending a foggy valley toward the lowest basin").
2. **`domain`**: `nature`, `engineering`, `physics`, `finance`, `daily_life`, `sports`, `transportation`, etc.
3. **`mapping`**: Explicit correspondence (`altitude = loss`, `slope = gradient`, `stride length = learning rate`).
4. **`limitations`**: Where the analogy breaks down (`Real neural loss surfaces have millions of dimensions and saddle points, unlike 3D terrain`).

## Rules

- Never replace a technical definition or formula with an analogy.
- Place analogies *after* or *beside* the core definition so the learner anchors intuition to real terminology.
