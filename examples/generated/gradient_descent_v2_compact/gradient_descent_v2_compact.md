# Gradient Descent — Study Notes

*Core optimization intuition, update rule, and variant trade-offs*

- **Subject:** Machine Learning
- **Learner Level:** Intermediate
- **Theme:** academic_sketchbook
- **Content Density:** compact

## Prerequisites

- Derivatives
- Loss Functions

## Learning Goals

- Compute parameter updates opposite to the loss gradient.
- Choose safe learning rates and compare SGD, Momentum, and Adam.

## Chapter 1: Gradient Descent Essentials

### 1. How Gradient Descent Minimizes Loss

#### Gradient Descent

> **Definition:** Iterative first-order optimization that steps parameters opposite to the loss gradient.

At each iteration, measure the uphill slope ∇J(θ) and step downhill by η∇J(θ). Closed-form zeroing fails for neural nets with millions of parameters, so repeated small steps are essential.

**Why it matters:** Powers nearly all modern neural network training.

> **[Pending AI Illustration — A ball rolling step-by-step down a curved valley loss landscape toward a minimum]**: No AI image generation provider is configured (INKMIND_IMAGE_PROVIDER=none).
- *Handwritten Labels:* Loss J(θ), Parameters θ, Minimum θ*
- *Annotations:* Direction of descent: -η∇J(θ)

**Update Rule:**

$$
\theta_{t+1} = \theta_t - \eta \nabla_{\theta} J(\theta_t)
$$

Variables:
- `θ_t`: Weights
- `η`: Learning rate
- `∇J`: Slope

**Analogy (nature):** A ball rolling down a foggy hillside toward the lowest basin

- *Mapping:* Altitude = loss; ground slope = gradient; stride length = learning rate.
- *Where it breaks down:* Real loss landscapes contain high-dimensional saddle points, unlike 3D terrain.

**Example: Minimizing J(θ) = θ²**

Start θ₀ = 4.0, η = 0.25, dJ/dθ = 2θ.

1. θ₁ = 4.0 - 0.25(8.0) = 2.0
2. θ₂ = 2.0 - 0.25(4.0) = 1.0
3. θ₃ = 1.0 - 0.25(2.0) = 0.5

**Result:** Loss falls 16 → 4 → 1 → 0.25.

**Concept Relationships:**
- **Learning Rate** (*controls step size*): Governs step stability vs speed.

> **Key Takeaway:** Step opposite the slope, scaled by η.

> *Margin Note:* Gradient points UPHILL — subtract it!

**Optimizer Quick Comparison**

| Method | Gradient | Strength | Caveat |
| --- | --- | --- | --- |
| Batch GD | Full dataset | Exact slope | Slow per epoch |
| SGD | Mini-batch | Fast + escapes shallow basins | Noisy updates |
| Momentum | EMA velocity | Cuts canyon oscillation | Adds β hyperparameter |
| Adam | 1st + 2nd moments | Adaptive step size | Use AdamW for weight decay |

> **Study Note:** If loss jumps to NaN by step 2, reduce learning rate η by 10x first!

## Glossary

- **Gradient ∇J(θ)**: Vector of partial derivatives pointing toward steepest ascent.
- **Learning Rate η**: Step-size multiplier controlling update magnitude.

## Source References

- examples/sample_input.md (p./slide 1)
