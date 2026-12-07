# Transformer Working Principle

*Mutual electromagnetic induction, turns ratio, and power transmission*

- **Subject:** Electrical Engineering
- **Learner Level:** Intermediate
- **Theme:** engineering_notes
- **Content Density:** compact

## Prerequisites

- Faraday's Law of Electromagnetic Induction
- Alternating Current (AC)

## Learning Goals

- Explain how an alternating magnetic flux transfers electrical energy without physical contact.
- Calculate primary/secondary voltages and currents from the turns ratio N₁/N₂.
- Distinguish ideal transformer equations from practical core and copper losses.

## Chapter 1: Electromagnetic Induction & Core Physics

How a laminated ferromagnetic core links primary input power to a secondary load.

### Mutual Induction & Windings

> **Goal:** Trace energy from primary AC source through core flux to secondary EMF.

#### Mutual Electromagnetic Induction

> **Definition:** The generation of an electromotive force (EMF) in a secondary coil caused by a time-varying magnetic flux created by current in a nearby primary coil.

An AC voltage across the primary winding drives alternating current, producing a changing magnetic flux Φ(t) guided by a high-permeability laminated iron core through the secondary winding. High-voltage transmission minimizes I²R line heat losses over long distances, while homes need safe low voltages—transformers convert between voltage levels efficiently. Because Φ(t) oscillates continuously under AC, Faraday's law induces EMF proportional to the number of turns in each coil. Pure DC produces constant flux (dΦ/dt = 0), so no steady voltage transforms. When used: AC power grids, chargers, isolation circuits, and impedance matching.

**Why it matters:** Without transformers, long-distance AC power distribution would waste massive energy as heat.

**Faraday's Induced EMF Law:**

$$
e = -N \frac{d\Phi}{dt}
$$

Variables:
- `e`: Induced EMF (Volts)
- `N`: Number of coil turns
- `dΦ/dt`: Rate of magnetic flux change (Wb/s)

*If dΦ/dt = 0 (steady DC), induced EMF drops to zero.*

**Analogy (engineering):** Two coupled bicycle gears linked by a shared chain of magnetic flux

- *Mapping:* Primary winding turns correspond to driving gear teeth; secondary turns correspond to driven gear teeth; voltage acts like rotational speed while current acts like torque.
- *Where it breaks down:* Unlike mechanical chains, magnetic coupling only transfers energy while flux is changing (AC), and real iron cores dissipate eddy-current and hysteresis heat.

**Concept Relationships:**
- **Turns Ratio** (*enables*): Sharing the same core flux dΦ/dt makes induced voltage proportional to coil turn count.

> **Key Takeaway:** Changing flux links the coils—no AC change means no transformation.

> *Margin Note:* Never connect a DC battery to an AC power transformer!

![Annotated Transformer Core & Windings](diagrams/transformer_schematic.svg)

*Primary AC excites flux Φ(t) inside the laminated core, inducing Vₛ across secondary turns Nₛ.*

### Turns Ratio, Current Scaling & Applications

> **Goal:** Solve voltage/current turns-ratio problems and classify step-up vs step-down.

#### Turns Ratio & Power Conservation

> **Definition:** The ratio of primary turns Nₚ to secondary turns Nₛ that sets voltage transformation while inversely scaling current in an ideal transformer.

Because the same flux threads both windings, Vₚ / Vₛ equals Nₚ / Nₛ. By conservation of energy (P_in ≈ P_out), stepping voltage up steps current down proportionally. Lets engineers trade high current for high voltage before sending power across miles of wire. If Nₛ > Nₚ, it is a step-up transformer (higher Vₛ, lower Iₛ). If Nₛ < Nₚ, it is a step-down transformer (lower Vₛ, higher Iₛ). When used: Substation step-up (11 kV → 220 kV) and neighborhood step-down (11 kV → 230 V).

**Ideal Transformer Voltage & Current Ratio:**

$$
\frac{V_p}{V_s} = \frac{N_p}{N_s} = \frac{I_s}{I_p}
$$

Variables:
- `V_p, V_s`: Primary & secondary RMS voltages
- `N_p, N_s`: Primary & secondary turn counts
- `I_p, I_s`: Primary & secondary currents

**Example: 240 V to 12 V Step-Down Adapter**

A charger steps 240 V mains down to 12 V using Nₚ = 1,000 primary turns supplying a 2.0 A load.

1. Turns ratio: Nₛ = Nₚ × (Vₛ / Vₚ) = 1000 × (12 / 240) = 50 turns
2. Ideal output power: P = Vₛ × Iₛ = 12 V × 2.0 A = 24 W
3. Primary current: Iₚ = Iₛ × (Nₛ / Nₚ) = 2.0 × (50 / 1000) = 0.10 A

**Result:** 50 secondary turns draw only 0.10 A from mains to supply 2.0 A at 12 V.

> **Key Takeaway:** Voltage scales directly with turns; current scales inversely so power stays balanced.

**Step-Up vs. Step-Down Transformers**

| Property | Step-Up (Nₛ > Nₚ) | Step-Down (Nₛ < Nₚ) |
| --- | --- | --- |
| Voltage | Vₛ > Vₚ | Vₛ < Vₚ |
| Current | Iₛ < Iₚ | Iₛ > Iₚ |
| Primary Application | Power plant → HV transmission lines | Pole/pad distribution → wall outlets |

## Glossary

- **Magnetic Flux Φ**: Total magnetic field passing through a core cross-section (Webers).
- **Eddy Currents**: Circulating currents induced inside solid metal cores; reduced by laminating thin sheets.

## Source References

- InkMind Engineering Demo Curriculum — Transformers
