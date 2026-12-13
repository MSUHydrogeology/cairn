# One-dimensional groundwater reference model

This model predicts hydraulic head along a confined aquifer and accounts for water entering, leaving and remaining in storage. Each implementation reads the same case. The tests use steady flow laws, a finite-interval transient solution and synthetic observations whose construction is given below.

<!-- promises: Defines the groundwater case and output contract, independent verification and validation references, numerical limits and benchmark protocol. -->

## Case and output contract

[The demo](cases/demo.json) is a complete case. JSON numbers are finite. Lengths use metres and time uses days. The aquifer has unit width across the section. A discharge per unit width has units m²/day. Each field is required.

| Field | Meaning |
|---|---|
| `id` | Nonempty case name. |
| `length_m`, `cells` | Positive length L and integer cell count N ≥ 2. Cell width d = L/N and centers xᵢ = (i + ½)d for zero-based i. |
| `thickness_m`, `storativity` | Positive constant saturated thickness b in m and dimensionless storage coefficient S > 0. |
| `interface_m`, `k_left_m_day`, `k_right_m_day` | Interior cell face a and positive hydraulic conductivities left and right, in m/day. Each cell's transmissivity T = bK in m²/day. Assign the first round(a/d) cells to the left zone. Require the distance from a/d to its nearest integer to be ≤ 64 ε max(1,N), with that integer between 1 and N−1. |
| `initial_head_m` | Uniform head at step zero. Constant boundary conditions take effect on the first step. |
| `left`, `right` | Each has fields `kind` and `value`. For `head`, the value is head in m at x = 0 or L. For `inflow`, it is a signed flow rate in m²/day, positive into the domain at that end. |
| `recharge_m_day` | Uniform signed vertical source R in m/day, positive into the aquifer. |
| `well` | Fields `x_m` in [0,L] and `extraction_m2_day` ≥ 0. A positive rate W withdraws water. Zero disables pumping. Put the whole discharge in one cell. Cell intervals include their left edge and exclude their right edge, except that x = L belongs to the last cell. Compute the cell coordinate z = (x/L)N. Treat a position within 8 ε max(1, \|z\|) of an interior integer as lying on that face. Then round down to the zero-based cell index, capped at N−1. |
| `dt_day`, `steps`, `output_steps` | Positive constant step length Δt and positive integer step count M. Require a finite final time MΔt. The nonempty array lists distinct increasing integer head-output steps from 0 through M. Physical time at step n is nΔt. |

Write two UTF-8, comma-separated tables in the caller's output directory. Use the literal headers below, one row per record, a decimal point, finite values and enough significant digits to round-trip a binary64 value. Both files contain only model outputs.

- `heads.csv` has columns `step,time_day,x_m,head_m`. Write each requested step in order, then every cell in increasing x. The step-zero head is the initial condition.
- `budget.csv` has columns `step,time_day,left_in_m2_day,right_in_m2_day,recharge_m2_day,well_out_m2_day,storage_m2_day,residual_m2_day`. Write every completed step 1 through M. Report rates at the new time. Recharge is RL, pumping is W, and positive storage means accumulation. The residual is left inflow + right inflow + recharge − pumping − storage.

For cross-language output comparisons, match the complete row roster and header, integer steps exactly, x and time within 1e−12 in their respective units, heads within 1e−9 m and each rate within 1e−8 m²/day. These are absolute differences. The public demo plot shows heads at all positive requested times and a distinguishable exact finite-interval curve for each matching time. Label distance in m, head in m, time in days and the reference curves as exact. The verification series below defines every reference ordinate.

## Water balance and stepping

Rightward discharge is q = −T ∂h/∂x. For each cell between faces l and r, backward Euler gives S d (hᵢⁿ − hᵢⁿ⁻¹)/Δt = qₗⁿ − qᵣⁿ + R d − Wᵢ, with Wᵢ nonzero only in the pumped cell. Interior face discharge equals (head on left − head on right) divided by d/(2T_left) + d/(2T_right). This puts the two half-cell resistances in series. At a fixed-head end the inward rate is (prescribed head − nearest new cell head) 2T/d. A prescribed inflow enters the same balance directly. Storage in the table is the sum of the left-hand side over all cells.

Use ε = 2⁻⁵². At every step check the residual magnitude against 1e−9 × max(1, |left| + |right| + |recharge| + |pumping| + |storage|) m²/day, using numerical rates in m²/day. Independently reconstruct total storage change over a run from its endpoint heads when both endpoints are available and compare to the sum of Δt × net external rate. Allow 1e−9 × max(1, sum of Δt × absolute external rates) m², per unit width. When both ends prescribe flow, initial head supplies the datum and total storage follows this same balance.

## Acceptance cases

Each native suite exercises the following named controls. A suite may group controls in one test file. The final three columns identify the samples, independent answer and allowed error. The sections below give the derivations and define the scaled steady and balance tolerances.

| Control | Samples | Reference | Limit |
|---|---|---|---|
| `series` | All final centers, adjacent same-zone pairs, both ends | Piecewise slopes −1, −⅓ and inward flows +1, −1 | Scaled steady head, slope and rate limits |
| `equal-zones` | Series case with equal K, all final centers and ends | Straight line 4−x/2 and flows +½, −½ | Scaled steady limits |
| `recharge` | All final centers and ends | Discrete parabola, continuum offset +0.00390625 m, inward rates −½ each | Scaled steady limits |
| `mixed-pump` and `mirrored-pump` | All centers and budget fields at steps 1 and 96 | Reflected profiles and swapped inflows at both times, steady kink and signed rates at step 96 | Scaled steady head and rate limits for matching quantities |
| `well-face` | Mixed pump moved to x = 1 m, plus a 0.2 m, 10-cell variant with interface at 0.1 m | Same tables at x = 1 and 1.25 m in the original case. In the variant x = 0.06 and 0.07 m give the same tables, with x = 0.059 m in the cell to the left. | Cross-language field tolerances |
| `closed-recharge` | Recharge case with two zero-flow ends | Spatially uniform H + Rt/S, storage RL | Scaled steady head and rate limits |
| `space-4`, `space-8`, `space-16` | All centers at 0.1 day | Exact finite-interval series | Error and ratio bands in refinement table |
| `time-4`, `time-8`, `time-16` | All centers at 0.1 day | Same continuum series | Error and ratio bands in refinement table |
| `validation` | Six held-out centers at final time | Synthetic observations and independent fitted-profile score | RMSE ≤ 0.125 m and within 1e−9 m of reference |
| `demo` | Public tables and positive-time plot series | Row and budget contract, analytic reference at plotted x and times | Head comparison 1e−9 m for exact overlays |
| `bench-small`, `bench-large` | Midpoint-adjacent head, stored volume and integrated net input at 0.1 day | Continuum head and storage integral | Workload-specific limits below |

The planted arithmetic-interface failure checks whether the `series` acceptance limit distinguishes the known wrong flux. Both implementations also check every case's per-step budget under the water-balance limit.

## Exact steady controls

For the following cases, compare final heads at every center to the stated discrete answer after the specified steps. Use 512 ε N max(1, maximum absolute reference head in m) m as the absolute tolerance. Apply the same expression to each expected steady boundary rate, replacing head scale by max(1, absolute expected boundary rates in m²/day). For slopes use twice the head tolerance divided by d. These limits cover accumulated arithmetic error at equilibrium.

- [Series resistance](cases/verification/series.json). With fixed heads 4 and 2 m, a = 1 m and T = 1 then 3 m²/day, q = (4−2)/(1/1 + 3/3) = 1 m²/day. The exact heads are 4−x on [0,1] and 3−(x−1)/3 on [1,4]. Adjacent centers within each zone have slopes −1 and −1/3. The inward rates are +1 and −1. Replacing the interface conductance by the arithmetic mean gives a total resistance of 23/12 days/m and q = 24/23 m²/day on this eight-cell grid. This planted wrong answer must fail the same flux check that accepts 1. For the equal-zone limit, set the right K equal to the left K and retain the two heads. Expect q = ½ m²/day and h = 4−x/2 throughout.
- [Recharge parabola](cases/verification/recharge.json). With H = 2 m at each end, T = 2 m²/day and R = ¼ m/day, the continuum head is H + R x(L−x)/(2T). Interior second differences give exactly −R/T on a quadratic. Symmetry puts −RL/2 inward at **each** end. The first cell must therefore have head H + R L d/(4T). Evaluating the continuum parabola at d/2 gives that head minus R d²/(8T). Adding the same R d²/(8T) at every center satisfies both boundary equations and preserves interior differences. Check both the discrete head and its positive continuum offset (0.00390625 m on d = ½ m).
- [Mixed pump](cases/verification/mixed-pump.json) and [its mirror](cases/verification/mirrored-pump.json). At steady state q = ½ before x = 1.25 m and ¼ after it, because the well takes ¼ m²/day. With T = 2, h = 2 + ¼(4−x)/2 to the right of the pumped center. To its left use h(1.25) + ½(1.25−x)/2. Check heads, the slope change at the third center, left inflow +½, right inflow −¼, pumping +¼ and zero storage to the steady rate tolerance. Interchanging the ends and reflecting the well gives h_mirror(x) = h(4−x) and exchanges the two inward rates. The two runs also agree under reflection at step 1. Moving the original well from x = 1.25 to its left cell face at x = 1 leaves its assignment and all outputs identical.
- For a prescribed flow at each end, start from the recharge case, set both ends to zero inflow and retain its uniform source. The exact head in every cell is H + Rt/S, both boundary rates are zero and storage is RL on each step. This checks the starting datum with two flow boundaries.

## Transient and refinement

For the [demo](cases/demo.json) and [refinement study](cases/verification/refinement.json), L = 1 m, T = S = ⅛ numerically and diffusivity D = T/S = 1 m²/day. The initial head is zero and the ends are held at 1 and 0 m for positive time. Writing u = x/L and τ = Dt/L², subtract the steady line 1−u. The remaining initial profile u−1 has Fourier sine coefficients −2/(kπ), from integrating 2(u−1) sin(k π u) over [0,1]. Thus the exact head in m for t > 0 is

```text
h(x,t) = 1 - u - sum_{k=1..infinity} 2 sin(k pi u) exp(-k^2 pi^2 tau)/(k pi).
```

Use terms k = 1,…,16 at the specified positive times. At the earliest demo time τ = 0.025, the absolute tail is less than 1e−31 m by comparison with a geometric series. The evaluation time for **both** refinements is exactly 0.1 day. The study file contains arrays `space` and `time` of complete cases, ordered coarse to fine. Measure the largest absolute head error in m over all cell centers at the final step of each case. Divide each coarser error by the next finer error.

| Study | N | Steps to 0.1 day | Expected maximum errors (m, rounded) | Required ratios |
|---|---|---|---|---|
| Space | 4, 8, 16 | 2048 each | 0.0224828, 0.00530547, 0.00136912 | 3.5 to 4.6 for both |
| Time | 64 each | 4, 8, 16 | 0.0352781, 0.0178109, 0.00894935 | 1.8 to 2.2 for both |

Require each error within 2% of its tabulated prediction, as well as the two ratios. In particular the finest spatial error exceeds 0.001 m, well above round-off. These predictions come from projecting the initial departure on discrete sine modes, independently of time marching. At center i the initial departure has modal terms Aₖ sin(kπ(i+½)/N), with Aₖ = −1/[N sin(kπ/(2N))] for k < N and A_N = −1/(2N). The last mode has twice the squared norm of the other modes. Each mode decays with λₖ = 4D sin²(kπ/(2N))/d². With M backward steps its final multiplier is (1 + λₖΔt)⁻ᴹ. Replacing that multiplier by exp(−λₖt) isolates the space-only solution. Comparing the two multipliers in the reconstructed heads bounds time contamination below 0.000072 m for each spatial trial. The space-only heads differ from the continuum by less than 0.000081 m on the 64-cell time grid.

## Synthetic held-out observations

[The observations](cases/validation/observations.csv) are an artificial exercise in scoring a simplified model. Water flows rightward at 1 m²/day from head 5 m at x = 0, with a prescribed inward rate of −1 m²/day at x = 4. The generating aquifer has T = 1, 2, 3 m²/day over [0,1], [1,2.5], [2.5,4]. Calculate truth as 5 minus the sum of the traversed lengths divided by the respective T values. The CSV records the full deterministic noise realization in m. Add the recorded noise once to the unrounded truth to obtain each observation. The `split` column fixes the two fitting locations and six held-out locations.

[The two-zone input](cases/validation/two-zone.json) fixes the break at 1 m, thickness at 1 m and each T from the two fitting heads. The first drop gives (5−4.235)/0.75 = 1.02 days/m² for 1/T on the left. The second gives (5−3.035−1.02)/2.25 = 0.42 days/m² on the right. Each port loads the frozen input and compares the final cell-center heads in m with `observed_head_m` at the six locations marked `holdout`. Use direct coordinate matches, with no interpolation or further fitting. For this exercise the acceptance limit is 0.125 m root-mean-square error, the square root of the mean of six squared differences. Independent steady integration of the fitted slopes gives 0.0524402658411 m. Check the six-point score within 1e−9 m of that reference and against the acceptance limit.

## Benchmarks

[The benchmark](cases/benchmark.json) gives two complete cases under `cases`, with one warm-up and five timed repetitions per case. These independently restart the demo transient at t = 0. The small and large cases use 128 cells × 32 steps and 512 cells × 128 steps. Time the same public in-memory numerical solve per repetition, including assembly, stepping and collecting its requested output arrays. Load input, start the runtime, render graphics, write files and score results outside the timed interval. Report all five wall times in seconds, median, minimum and maximum, with hardware, OS, runtime and source revision. Compare measurements over time within the same runtime.

Every copy's benchmark program follows one design. It reads the case list, the warm-ups and the repetitions from the benchmark file. It solves and checks every warm-up and every timed run, and does each check outside the timed interval. It times only the public solve, with the language's standard monotonic clock; R uses `Sys.time()`, because base R has no monotonic clock finer than a millisecond. It releases or drops the previous run's result before the timer starts; in a garbage-collected runtime, a collection during the solve is accepted. One function builds the whole report from the benchmark file, the source revision and a hardware label (the machine architecture when none is given), and the program prints it to standard output as one JSON object with exactly these fields:

- Top level: `hardware`, `os`, `runtime`, `source_revision`, `warmups`, `repetitions` and `cases`, one object per case in file order.
- Each case: `id`, `cells`, `steps`, `wall_seconds` (every timed run, in order), `median_seconds`, `min_seconds`, `max_seconds`, `phase_median_seconds` (an object with `setup`, `steps` and `balance`), and the checked values of the last timed run: `midpoint_left_head_m`, `stored_volume_m2`, `integrated_input_m2` and `max_balance_residual_m2_day` (the largest absolute per-step residual).

Each copy's benchmark test builds the report for this file and checks its field names, one wall time per repetition and a non-empty `hardware`, `os` and `runtime`.

For each workload, check the budget residual on every step and the final head at the center immediately left of L/2. The exact heads at 0.1 day there are 0.266529629940 and 0.263696260131 m respectively. Allow 0.005 m for the small case and 0.0015 m for the large case. Independently integrate the continuum head over x for final storage gain per unit width. The steady line integrates to L/2 and each sine integrates to L[1−(−1)ᵏ]/(kπ). Multiplying the integrated head by S gives 0.0436176191392 m² at 0.1 day. Compare this to both the final stored water (sum S d hᵢ) and the integrated net external rate (sum Δt × [left + right + recharge − pumping]). Allow 0.0004 m² for the small case and 0.00012 m² for the large case. These numerical tolerances account for time and space discretization. Speed has no acceptance threshold.
