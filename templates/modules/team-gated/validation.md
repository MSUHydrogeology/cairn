# Verification and validation of scientific models

<!-- promises: Helps projects design independent numerical checks and judge fit against observations for a stated scientific objective. -->

Start with the scientific objective and where the model will be used.
**Verification** asks whether the code solves its equations correctly.
**Validation** asks whether the model is adequate for the intended use.
A **result comparison** asks whether the answer changed from an earlier
accepted run of the same case. The optional Scientific Operator guide
describes how to compare and record those runs.

Keep one row per objective in the project record.

| Objective | Check and tolerance | Reference | Who decides what a miss means |
| --- | --- | --- | --- |
| State the quantity, purpose and conditions | Name the comparison, metric and units | Name the equation, data or accepted run | Name the responsible person |

## Verify the solution

Choose the smallest case that exercises a plausible error. Set a tolerance
before running and explain its basis, such as rounding or discretization
error. In a disposable copy, introduce the named error once and check that
the same comparison detects it.

- **Analytical solution.** Derive a head or flux independently to catch an incorrect coefficient or boundary. It covers the conditions in that solution.
- **Manufactured solution.** Choose an answer and derive the forcing needed to produce it. This can exercise terms together. A simple choice can cancel the term you want to check.
- **Conservation, bounds or limiting case.** Check mass balance, a physical bound, or the zero-forcing limit. A model can conserve total mass while moving it to the wrong place.
- **Refinement.** As the grid or time step shrinks, check that error falls at the method's expected rate. Hold the other error small to isolate the rate you are measuring.
- **Known response to a change.** Reflect a symmetric problem and expect the output to reflect. A mistake that preserves the symmetry can still pass.
- **Comparison with another code.** Compare matching inputs, units and outputs. Disagreement can expose translation differences. Both codes can share an error.

For a recharge sign check, use a confined aquifer with eight half-metre
cells, transmissivity 2 m²/day, zero flow at both ends and no wells.
Start every cell at head 2 m, use storativity 0.125, and apply uniform
recharge of +0.25 m/day for one day in one time step. Storage alone gives a
rise of 0.25 × 1 ÷ 0.125 = 2 m. Check every final head against 4 m within
10⁻⁹ m, a rounding allowance for this tiny case with a spatially uniform
exact solution. Reversing the recharge sign gives 0 m and must fail the
same comparison. Decide whether a small case like this belongs among the
project's promise tests.

## Judge fit for the intended use

Choose observations, conditions, metrics and decision criteria before
running. Match locations, times and units. Report missing observations as
missing and state the coverage. If a cutoff is arbitrary, show how the
conclusion changes across plausible cutoffs. Keep fitting observations
separate from the periods or sites used to judge predictions. If the data
cannot support a split, report that skill on held-out data is untested.
Synthetic observations can check the scoring procedure. For a real-world
claim, use observations representative of the intended conditions and
state what places, periods and conditions they cover.

Keep validation runs outside the test graph. Record raw scores privately.
If the responsible scientist accepts a poor fit, record who accepted it
and why in the private run record. Publish only approved non-private facts.
Decide which claims need a validation summary in release notes.

Further reading on manufactured solutions and checking hydrological models
against observations. [Salari and Knupp (2000)](https://doi.org/10.2172/759450).
[Klemeš (1986)](https://doi.org/10.1080/02626668609491024).
