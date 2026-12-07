# Gradient Descent

*From intuition and partial derivatives to SGD, Momentum, and Adam*

- **Subject:** Machine Learning
- **Learner Level:** Intermediate
- **Theme:** minimal_notebook
- **Content Density:** compact

## Prerequisites

- Derivatives & Chain Rule
- Loss Functions

## Learning Goals

- Understand why iterative optimization is needed when closed-form solutions fail.
- Trace the role of the gradient vector and learning rate in every parameter update.
- Recognize local minima, saddle points, and how SGD, Momentum, and Adam improve convergence.

## Chapter 1: Understanding Gradient Descent

How machine learning models iteratively turn prediction errors into better weights.

### Core Mechanism & Update Rule

> **Goal:** Connect the loss landscape slope to parameter updates.

#### Gradient Descent

> **Definition:** An iterative first-order optimization algorithm that adjusts model parameters opposite to the gradient of a loss function to minimize error.

Gradient descent repeatedly measures the slope (gradient) of the loss surface at the current parameter values and takes a small step downhill. Complex models like neural networks have millions of nonlinear parameters, so setting derivatives to zero analytically has no closed-form solution. At step t, compute the gradient vector pointing uphill, negate it to point downhill, scale by the learning rate η, and subtract from current weights θ. When used: Training linear/logistic regression at scale, neural networks, and differentiable parametric models.

**Why it matters:** Virtually every modern deep learning optimizer is built on top of gradient descent.

**Parameter Update Rule:**

$$
\theta_{t+1} = \theta_t - \eta \nabla_{\theta} J(\theta_t)
$$

Variables:
- `θ_t`: Model parameters at step t
- `η`: Learning rate (step size)
- `∇J(θ_t)`: Gradient of loss J with respect to θ

*Subtracting the gradient moves in the direction of steepest local decrease.*

**Analogy (nature):** A ball rolling down a foggy hillside toward the lowest valley

- *Mapping:* Height represents loss J(θ); horizontal position represents model weights θ; local slope under the ball is the gradient; and step size is governed by learning rate η.
- *Where it breaks down:* High-dimensional loss surfaces have saddle points and plateaus unlike 3D terrain, and pure gradient descent has no physical inertia unless Momentum is added.

**Example: Minimizing J(θ) = θ² numerically**

Start at θ₀ = 4.0 with learning rate η = 0.25 and gradient dJ/dθ = 2θ.

1. Step 1: gradient = 2(4.0) = 8.0 → θ₁ = 4.0 - 0.25(8.0) = 2.0
2. Step 2: gradient = 2(2.0) = 4.0 → θ₂ = 2.0 - 0.25(4.0) = 1.0
3. Step 3: gradient = 2(1.0) = 2.0 → θ₃ = 1.0 - 0.25(2.0) = 0.5 (converging toward 0)

**Result:** Loss drops from 16.0 → 4.0 → 1.0 → 0.25 in three iterations.

**Concept Relationships:**
- **Learning Rate** (*controls step size*): Scales how aggressively parameters move along the negative gradient.
- **Loss Function** (*depends on*): Defines the error surface whose slope gradient descent descends.

> **Key Takeaway:** Move opposite to the gradient, scaled carefully by the learning rate.

> *Margin Note:* Gradient points UPHILL — always subtract it!

![Loss Landscape, Step Size & Minima](diagrams/gd_loss_landscape.svg)

*Iterative downhill steps follow -η∇J(θ) while watching out for shallow local basins.*

### Learning Rate, Local Minima & Optimizer Variants

> **Goal:** Compare Batch GD, SGD, Momentum, and Adam in practice.

#### Learning Rate & Minima

> **Definition:** The hyperparameter η controlling parameter step magnitude on each update across a potentially non-convex loss surface.

Learning rate determines how far weights move per gradient evaluation, while local minima and saddle points shape where the trajectory settles. A raw derivative gives direction and steepness, not a safe step scale. Tiny η causes painfully slow progress; oversized η bounces across valley walls or diverges. SGD introduces mini-batch noise that helps escape shallow local minima, Momentum accumulates velocity across consistent gradients, and Adam scales η per parameter. When used: Tuning η (and schedules like cosine decay) is the single highest-leverage training decision.

**Concept Relationships:**
- **SGD** (*specializes*): Computes noisy gradients on mini-batches for speed and escaping shallow traps.
- **Adam** (*specializes*): Combines Momentum (1st moment) with adaptive per-parameter step scaling (2nd moment).

> **Key Takeaway:** SGD brings speed and noise; Momentum smooths canyons; Adam adapts step sizes automatically.

**Gradient Descent Optimizer Family**

| Method | Gradient Estimate | Key Advantage | Watch-out |
| --- | --- | --- | --- |
| Batch GD | Entire dataset | Exact, stable direction | Too slow on large datasets |
| Mini-batch SGD | Small random batch | Fast updates + escapes shallow minima | Oscillates without LR decay |
| Momentum | EMA of past gradients | Speeds through narrow ravines | Extra momentum hyperparameter β |
| Adam | 1st + 2nd gradient moments | Works well out of the box | May need decoupled weight decay (AdamW) |

![From Loss Function to Modern Optimizers](diagrams/gd_optimizer_map.svg)

*Prerequisite and specialization relationships connecting core optimization ideas.*

> **Study Note:** If loss explodes to NaN in iteration 2, cut learning rate η by 10x first!

## Glossary

- **Gradient ∇J(θ)**: Vector of partial derivatives pointing in the direction of steepest ascent.
- **Learning Rate η**: Scalar step size multiplier applied to the negative gradient.
- **Saddle Point**: Zero-gradient point that curves up in some directions and down in others.

## Source References

- examples/sample_input.md (p./slide 1) — Gradient Descent
