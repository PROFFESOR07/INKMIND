# Gradient Descent in Machine Learning

## What is a Loss Function?
Loss Function is defined as a mathematical function that measures how wrong a model's predictions are compared to the true target values. For example, Mean Squared Error is $J(\theta) = \frac{1}{n}\sum_{i=1}^n (\hat{y}_i - y_i)^2$.

## Derivatives and the Gradient
Gradient refers to the vector of partial derivatives pointing in the direction of steepest ascent of the loss surface. Gradient Descent depends on derivatives to know which direction reduces error.

## Gradient Descent Update Rule
Gradient Descent is an iterative first-order optimization algorithm that updates parameters in the opposite direction of the gradient:

$$\theta_{t+1} = \theta_t - \eta \nabla_\theta J(\theta_t)$$

Learning Rate controls step size during parameter updates. Too small a learning rate converges slowly; too large a learning rate overshoots the minimum.

## Local Minima, Saddle Points, and Optimizers
Optimization over non-convex neural networks encounters local minima and flat saddle points. SGD updates using random mini-batches instead of the full dataset. Momentum accelerates descent across consistent slopes, and Adam adapts per-parameter learning rates using first and second moment estimates.

| Optimizer | Update Strategy | Trade-off |
| --- | --- | --- |
| Batch GD | Full dataset gradient | Smooth but slow on large data |
| SGD | Mini-batch noisy gradient | Fast, escapes shallow minima |
| Adam | Adaptive per-parameter step | Fast convergence, extra state memory |
