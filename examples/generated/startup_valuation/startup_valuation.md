# Startup Valuation & Cap Tables

*Pre-money, post-money, equity dilution, and founder-investor ownership math*

- **Subject:** Finance & Venture Capital
- **Learner Level:** Beginner
- **Theme:** whiteboard_classroom
- **Content Density:** compact

## Prerequisites

- Basic Percentages & Share Counts

## Learning Goals

- Compute post-money valuation and investor ownership accurately from pre-money terms.
- Understand why dilution shrinks ownership percentage without necessarily shrinking dollar wealth.
- Build and verify a simple post-seed capitalization (cap) table.

## Chapter 1: Valuation Mechanics & Dilution

How startup equity rounds price new shares and reshape ownership.

### Pre-Money vs. Post-Money Valuation

> **Goal:** Distinguish company value before cash arrives from value immediately after.

#### Pre-Money & Post-Money Valuation

> **Definition:** Pre-money valuation is the agreed value of a startup before new investment cash arrives; post-money valuation adds the new investment cash to the pre-money value.

When investors put fresh cash into a company, that cash sits on the company's balance sheet—raising total company value immediately. Founders and investors need an unambiguous anchor to calculate what percentage of the company a check buys. Add investment amount I to Pre-Money P to get Post-Money M. Investor percentage equals I / M, and existing founders keep P / M. When used: Pricing priced equity rounds (Seed, Series A, etc.) and converting SAFEs.

**Why it matters:** Confusing '$1M on a $4M pre-money' with '$4M post-money' shifts founder dilution by 5 percentage points!

**Post-Money & Investor Ownership:**

$$
V_{\text{post}} = V_{\text{pre}} + I, \qquad \text{Investor \%} = \frac{I}{V_{\text{post}}}
$$

Variables:
- `V_pre`: Pre-money valuation
- `I`: New capital invested
- `V_post`: Post-money valuation

**Concept Relationships:**
- **Equity Dilution** (*causes*): Issuing new shares to investors expands the total share count, reducing existing percentage ownership.

> **Key Takeaway:** Always divide the check size by POST-money valuation, never pre-money.

> *Margin Note:* Ask term-sheet writers: is that valuation PRE or POST?!

### Equity Dilution & Cap Table Walkthrough

> **Goal:** Trace how issuing new shares dilutes founders while preserving share value.

#### Equity Dilution

> **Definition:** The reduction in existing shareholders' percentage ownership when a company issues new shares in a financing round or option pool expansion.

Founders hold the exact same share count before and after the round, while new investor shares increase the denominator. Raising capital to hire engineers, build product, and capture market share can make an 80% slice worth far more than 100% of a stalled business. Compute price per share PPS = V_pre / Existing Shares, then issue New Shares = Investment / PPS. When used: Every priced round, employee option pool creation, or SAFE conversion.

**Analogy (finance):** Baking a bigger pizza rather than cutting away your existing slices

- *Mapping:* Your original 4M-dollar pizza gets $1M of fresh dough added on the side to form a $5M pizza. Your slice still has $4M of pizza, even though it now represents 80% of the larger pie instead of 100%.
- *Where it breaks down:* Preferred shares often include 1x liquidation preferences and protective provisions, meaning exit payouts at low valuations do not split strictly pro-rata.

**Example: Seed Round Cap Table Calculation**

Two co-founders own 1,000,000 shares total (500,000 each) and raise $1,000,000 at a $4,000,000 pre-money valuation.

1. Post-money valuation = $4,000,000 + $1,000,000 = $5,000,000
2. Price per share (PPS) = $4,000,000 / 1,000,000 = $4.00 per share
3. New investor shares issued = $1,000,000 / $4.00 = 250,000 shares
4. Total post-round shares = 1,250,000 → Investor owns 250k / 1.25M = 20%; each founder owns 500k / 1.25M = 40%

**Result:** Each founder's stake drops from 50% to 40%, still valued at $2.0M per founder ($4.0M × 50% = $5.0M × 40%).

> **Key Takeaway:** Good dilution trades a smaller percentage for faster growth of total pie value.

**Post-Seed Cap Table ($1M raised at $4M Pre-Money)**

| Shareholder | Shares | Ownership % | Implied Paper Value |
| --- | --- | --- | --- |
| Founder A | 500,000 | 40.0% | $2,000,000 |
| Founder B | 500,000 | 40.0% | $2,000,000 |
| Seed Investor | 250,000 | 20.0% | $1,000,000 |
| Total (Post-Money) | 1,250,000 | 100.0% | $5,000,000 |

![Pre-Money to Post-Money Ownership Split](diagrams/equity_dilution_diagram.svg)

*Issuing 250,000 new shares dilutes founders from 100% to 80% while keeping their stake worth $4M.*

> **Study Note:** Watch the option pool shuffle: investors often ask for an unallocated ESOP pool INSIDE the pre-money valuation!

## Glossary

- **Cap Table**: Ledger listing every shareholder's share counts, classes, and ownership percentages.
- **PPS (Price Per Share)**: Pre-money valuation divided by fully diluted pre-round shares.

## Source References

- InkMind Finance Demo Curriculum — Startup Valuation
