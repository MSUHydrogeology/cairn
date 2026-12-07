# Plan: Build the Python and MATLAB groundwater reference projects

**Source proposal**: dev/proposals/archive/2026-12-07-codex-python-matlab-reference-model.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-07
**Rules that apply**: [testing](../../rules/testing.md), [conventions](../../rules/conventions.md), and [scientific verification](../../agent_collaboration.md#verification).

## Build summary

Deliver two independently runnable native groundwater projects and a recorded Python graph pass on the Mac.

## What exists

Cairn's graph can select and record Python tests in an independent Git repository. No reference repos exist at the chosen Mac run location yet. Python 3.13.13 is present. MATLAB initially reported an expired license. The Maintainer reactivated it and a startup probe verified R2026a Update 2 with the base MATLAB license available.

## The work

Proposed paths:

- `reference-model/`

1. **Scientific contract.** Commit the specification and cases together before either solver. Freeze units, the JSON/CSV contract, signs, sample locations and times, error metrics and tolerances. Include the boundary-corrected recharge parabola, two-zone slopes and flux, equal-conductivity limit, mirrored mixed-flow signs, off-center pump location and balance, and separate space and time convergence against the analytic finite-interval transient. At the preset time, control the other error and keep the spatial error above round-off. Freeze the validation inputs from the fitting points and the held-out scoring limits. Fix the benchmark workloads, timed region, repetitions and independent head and water-balance answers. An independent reader checks the committed inputs, positive control and a representative planted fault before either solver is written.
2. **Native projects.** Build Python and MATLAB in separate, sibling source folders. Each gets a solver, a public run and plot entry, native tests and benchmarks, its own project settings and instructions. Both consume the same committed cases with local paths, use the agreed tables and keep timing on each runtime's own baseline. The ports can be written in parallel after the scientific check. Test graph guards name only the source and the case data a test actually uses. Maintain at least two independently guarded Python test-file groups for the stored-result control.
3. **Standalone runs and evidence.** In the root README, give the reproducible source-to-run steps and scope of the graph module export. Initialize the two chosen local Git repositories independently, copy the corresponding source and scientific cases from an exact Cairn revision, and copy the graph module and necessary core helpers at a pinned revision. Keep user work outside those two destinations out of the operation and avoid overwriting a pre-existing unrelated repository. Use temporary locations outside tracked paths for tables and plots. Retain the recorded graph in the designated Python run repository. Add the archived-proposal links and outcome status to the release board once implementation has evidence.

## Scope check

The [accepted proposal](../../proposals/archive/2026-12-07-codex-python-matlab-reference-model.md) has two outcomes. This plan covers both native projects and the Python graph. The MATLAB graph remains a required second outcome queued against a pinned, verified [#114 adapter](../../PLANNING.md#v0101). Native MATLAB tests are part of this plan. This plan changes no doctrine, release packager, graph engine, adopter install or root test configuration. It adds no other port and no external data.

## Shown working

- Check the shared mathematical controls and record a discriminating planted error. Match the expected named cases to completed passing outcomes in each native suite. Run both public commands, verify the plots' reference series and axis labels, and compare the requested head and budget fields within the specified tolerance. Time both benchmark sizes in each runtime and record correctness checks, warm-up, repetitions, median and spread.
- Configure local source, tests and cases as graph inputs. Record two named passing files using `run --files` and `status`. Commit a reversible change to one case in the independent Python repository. Use `select BASE HEAD` and `status` to show the affected file is selected and stale and the unrelated named file remains green. Revert the verification edit and confirm the original pass applies. Confirm different Git common directories.
- Check the committed model paths against Cairn's actual graph discovery and exact/prefix ZIP selectors. Identify one known Cairn test and one shipped member as positive controls. Run claim, link, snippet and neutrality checks and scan new model prose directly with the existing content scanner. Preserve the tracked-tree marker checks. Run the committed graph coverage comparison and record scoped limits. Capture the Cairn revision, tool pin, runtime versions and counts. Keep the plan open if native evidence is missing.

## Plan costs

The worktree had no Meter binding at archive. Backfilled from this repository's verified main-checkout Meter evidence through archive commit `d6f1973f9`. Meter reported partial coverage. Test time and agent turnaround are unknown.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| decision | gpt-6.2-sol | high | 7 | 552069.8 | unknown | unknown |
| planning | gpt-6.2-sol | high | 23 | 1897214.2 | unknown | unknown |
| plan-review | gpt-6.2-sol | high | 14 | 204418 | unknown | unknown |
| plan-response | gpt-6.2-sol | high | 10 | 862717.8 | unknown | unknown |
| 1. Scientific contract | gpt-6.2-astra | frontier | 11 | 459870.4 | unknown | unknown |
| standalone-integration | gpt-6.2-sol | high | 26 | 2392694.4 | unknown | unknown |
| scientific-gate | gpt-6.2-sol | high | 37 | 3379253 | unknown | unknown |
| implementation-python | gpt-6.2-sol | high | 23 | 400534.8 | unknown | unknown |
| implementation-matlab | gpt-6.2-sol | high | 32 | 379371.2 | unknown | unknown |
| implementation-python-review | gpt-6.2-sol | high | 14 | 174459.6 | unknown | unknown |
| well-face-clarification | gpt-6.2-sol | high | 20 | 1828373.2 | unknown | unknown |
| implementation-matlab-review | gpt-6.2-sol | high | 15 | 165251.2 | unknown | unknown |
| export-scope | gpt-6.2-sol | high | 10 | 786661.2 | unknown | unknown |
| plot-export | gpt-6.2-sol | high | 8 | 68252.8 | unknown | unknown |
| implementation-handoff | gpt-6.2-sol | high | 16 | 147682.8 | unknown | unknown |
| code-review | gpt-6.2-sol | high | 7 | 110578 | unknown | unknown |
| closeout | gpt-6.2-sol | high | 3 | 27463.6 | unknown | unknown |
| archive | gpt-6.2-sol | high | 3 | 31548 | unknown | unknown |

Commits: 13 before the archive commit (changed the plan or name it).

## Plan review -- Codex (Independent Internal Plan Reviewer) -- 2026-12-07

**Model**: GPT-6.2 Sol, medium

**Reviewed commit**: `09d48ca79`

The plan keeps both accepted outcomes. Tighten the acceptance steps before
implementation so the scientific checks and graph proofs can each detect the
failure they cover. The plan records a MATLAB licensing failure. The
coordinator later reported successful startup on the Mac after the Maintainer
reactivated MATLAB R2026a Update 2. Work on the contract can start once the
plan findings are resolved.
Both ports can proceed after the independent check of that contract.

I read the committed plan, accepted proposal, root graph settings, installer
file map, graph selector, runner and roster, release selector, and prose and
marker checks. I used the existing `tests/` graph root, the install map's
`test_graph_plugin.py` entry, and the release keep list's `README.md` entry
as known positives when tracing the proposed boundaries. I ran neither model,
native suite, graph run, nor release build. I read the reported license failure
in the plan and did not attempt MATLAB startup.

**Foundations**

1. **What already exists?** The pinned test-graph install map, local runner,
   release selectors and content scanner cover the required tooling.
2. **Is the arc complete?** The three stages have the right order. Acceptance
   of the first outcome remains open until native MATLAB evidence exists, and
   the independent MATLAB graph outcome depends on the adapter in #114.
3. **Is there a simpler set of changes?** Use one frozen acceptance table in
   the shared specification and the same two Python files in the selection,
   recording and invalidation checks.

**[P1] Bind the scientific review to one committed specification and case
revision.** Step 1 and the first acceptance bullet name the recharge boundary
correction and analytic transient, but leave the required controls implicit.
A review of those two cases alone would miss a reversed sign at a specified
flow boundary or a misplaced well. Add an acceptance table in the specification
for the two-zone flux and slopes, recharge exactness and separate continuum
offset, both transient refinement orders with preset sample times and the other
error controlled, mirrored mixed-flow boundaries, the off-center pumping
location and balance, and the equal-conductivity limit. Give each case an
independently derived answer, named samples and limits. Fix the fitting inputs,
recorded noise, held-out split, error metric and limit before either port scores
it. Record one passing control and one representative planted failure against
the specification before either solver is written. Run the controls in each
native port using its own assertions. [Accepted scientific cases](../../proposals/archive/2026-12-07-codex-python-matlab-reference-model.md#scientific-model-and-cases)
· [Verification rules](../../agent_collaboration.md#verification)

**[P2] Define complete native evidence and the benchmark record.** In the
first acceptance bullet, a “nonempty completed pass” could describe a run that
skips an expected case. Require results for every expected case, with zero
failures, skips or incomplete cases. Check data and labels from the public plot
route and compare public head and budget tables only after both independent
suites pass. For each preset workload, require the independent water balance
and reference head or drawdown. Record hardware, runtime, revision, repetitions,
median and spread for warmed solves with setup and plotting outside the timed
interval. This preserves the accepted correctness and timing criteria.
[Accepted native delivery](../../proposals/archive/2026-12-07-codex-python-matlab-reference-model.md#delivery-and-review)
· [Accepted benchmark](../../proposals/archive/2026-12-07-codex-python-matlab-reference-model.md#scientific-model-and-cases)

**[P3] Use the same positive controls for graph selection and saved-result
invalidation.** Step 2 names distinct guards. A case outside the configured graph
roots cannot make its saved result stale. Configure the test, source and case
roots in the export. Use the pinned module map and core helpers at their
installed paths. Record both expected named files as green using
`run --files` and `status`. Run `select BASE HEAD` on the committed
single-case change and show it selects the affected file. Show in `status`
that the affected file is stale and the other remains green. Revert the
verification edit and confirm the original result applies again. Resolve test
imports and cases inside the runner's committed checkout so that a pass refers
to the exported source. [Graph paths and input classes](../../tools/test_graph.py)
· [Graph runner](../../tools/test_graph_run.py)
· [Installer map](../../../install/_scaffold/config.py)

**[P4] Name the boundary proofs and the standing prose gates.** In the final
acceptance bullet, compare the committed reference paths against actual
configured graph discovery and keep-list selection. Show one known Cairn test
and one known shipped member in the respective results so an empty output
cannot pass. The release builder's exact-path and prefix rules can be checked
against the committed tree without creating a release tag. Keep the Markdown
integrity and direct content scans, name the applicable standing prose gates,
and leave the security marker checks at their existing trigger. State that the
plan touches no doctrine surface. [Root graph configuration](../../../pyproject.toml)
· [Release selector](../../release/build_release_zip.py)
· [Markdown integrity check](../../../tests/check_cairn.py)
· [Prose gates](../../agent_collaboration.md#verification)

**Briefing for the Maintainer.** The reported startup makes the native checks
feasible on the Mac. Completion still requires results from the native suite,
public run and benchmark. The separate #114 adapter needs evidence of discovery,
complete per-file results and input invalidation in the reference layout.

## Response to plan review -- Codex (Implementation) -- 2026-12-07

Accepted P1 through P4. The plan names the scientific discriminators and the complete native, benchmark, Python graph and collection evidence. The license startup check passed. Native execution and results remain part of implementation.

## Scientific evidence before implementation

The shared specification and cases are fixed at `9be30ffe`. The author
audited 14 complete inputs, six refinement predictions, six held-out
observations and both benchmark workloads.

I received a separate check from the independent scientific verifier.
They read the committed fixtures, integrated the face resistances and
sources and used a discrete sine transform and an independent
continuum image series. The series case gave 1 m²/day to round-off.
The planted arithmetic-interface answer gave 1.043478 m²/day and failed
the same 9.095 × 10⁻¹³ m²/day limit. The recharge offset was +0.00390625 m
at each center. Equal zones, off-center pumping, mirrored flow and the
well-on-face controls matched the reference.

Halving the cell width reduced errors by factors of 4.238 and 3.875.
Halving the time step reduced errors by 1.981 and 1.990. The verifier
confirmed both limits on interference from the other error source.
The six held-out points scored 0.052440265841064 m, below 0.125 m.
Both benchmark cases met their independent head and water-budget limits.
These checks used analytical and arithmetic probes. The native suites,
public entry points and timing runs still need to be exercised.

## Implementation evidence

The independent run repositories are `~/Modeling/cairn-reference-runs/python`
and `~/Modeling/cairn-reference-runs/matlab`, each with its own `.git`
directory. Their initial commits are `2c2affa` and `62c8c0f`, exported from
Cairn `83f289f13` with the graph tools pinned to `cacbc347d`. The final
`a19d3cce` plot change was exported to MATLAB run commit `d1b6d18`.

- Python 3.13.13 passed all 19 named native cases. The graph recorded five
  cases across `reference-model/python/tests/canary/test_import.py`,
  `reference-model/python/tests/test_series.py` and
  `reference-model/python/tests/test_recharge.py`. Native pytest passed the other 14 cases across
  `test_demo.py`, `test_pump.py`, `test_refinement.py` and `test_validation.py`.
  The graph declined the seven-file selection at its whole-graph approval gate.
- MATLAB R2026a Update 2 (`26.1.0.3251617`) passed all 11 named native
  cases. Both suites completed with zero failures, skips or incomplete cases.
  After the plot contrast fix, MATLAB passed the focused public test again
  and exported a PNG with readable axes and legend.
- Both public run commands produced the same table headers, row order and
  requested times. The demo has 128 head and 128 budget rows. The pump case
  has 24 head and 96 budget rows. All numeric fields agreed within the
  specification limits. The largest absolute head difference was
  3.22 × 10⁻¹⁵ m. The largest absolute budget difference was
  1.39 × 10⁻¹⁴ m²/day. Public plot checks exercised curve data and labels.
- In the Python run repository, changing only the series case at `6f15258`
  selected only `test_series.py` and marked its result stale.
  `test_recharge.py` stayed green. The revert at `e62c90f`
  restored the original bytes and green results.
- Cairn graph discovery and the release ZIP selectors excluded all 39 model
  paths. `tests/test_intents.py` was a positive discovery control, and
  `README.md` and `install/scaffold.py` were positive release controls for
  the exact and prefix rules. Claim, link, snippet and direct content checks
  passed on model prose. Neutrality reported zero failures. The tracked-file
  security marker check passed. Cairn's committed graph coverage command exited
  zero with advisory findings on existing Cairn paths. This is scoped evidence
  for the reference model. Release certification was outside this run.

On an Apple M4 Pro (Mac16,8), macOS 27.2.1, both benchmark drivers checked
reference head, storage and water balance before accepting each workload's
timings. Both used `83f289f13`, one warm-up and five timed solves per workload.
Setup and plotting were outside the timed region. Times are in seconds.

| Runtime | Cells × steps | Five elapsed times | Median | Min–max |
|---|---:|---|---:|---|
| Python 3.13.13 | 128 × 32 | 0.000942875, 0.000933458, 0.000918500, 0.000933834, 0.000918167 | 0.000933458 | 0.000918167–0.000942875 |
| Python 3.13.13 | 512 × 128 | 0.014332000, 0.014301542, 0.014391792, 0.013927500, 0.014261667 | 0.014301542 | 0.013927500–0.014391792 |
| MATLAB R2026a Update 2 | 128 × 32 | 0.029212292, 0.018874042, 0.012829458, 0.011516333, 0.012594583 | 0.012829458 | 0.011516333–0.029212292 |
| MATLAB R2026a Update 2 | 512 × 128 | 0.013250708, 0.014083042, 0.013609792, 0.013085417, 0.012048417 | 0.013250708 | 0.012048417–0.014083042 |

Remaining accepted outcome waits on a pinned #114 MATLAB adapter with native
discovery, complete per-file results and tracked case invalidation.

## Code review -- Codex (Independent Internal Code Reviewer) -- 2026-12-07

**Model**: GPT-6.2 Sol, medium

**Reviewed commit**: `dead5a20`

The native projects and the Python graph meet this plan's acceptance criteria.
I found four public-route gaps in the initial source and one gap in the export
instructions. I checked the corrections in the committed diff. No findings
remain open for this plan.

I read the frozen specification and scientific evidence, both ports and their
scientific assertions, the benchmark drivers, the graph and installer paths,
and the implementation evidence. I matched the recorded case counts, complete
public tables and plot checks, and timed workloads to the plan. The saved Python
results became stale only for the file that used the changed case, and the
revert restored that file's pass. I checked the source diff for whitespace
errors. I did not rerun either native suite, the graph probe, benchmarks, or
release certification. The runtime evidence covers the Mac and the named
cases. It does not establish solver accuracy for arbitrary inputs.

**Foundations**

1. **What already exists?** The standalone Python run reuses the installer-mapped graph scripts and the repository-root helper. I checked that the mapped tool files and their installer copies have matching Git blobs.
2. **Is the arc complete?** Both ports ran independently. The record includes named native results, public outputs, the two reference-checked workloads per runtime, the Python graph proof and the two Cairn collection limits.
3. **Is there a simpler set of changes?** The scoped graph export and native MATLAB path setup give each project its own test entry without a second installer.

**Findings resolved in the reviewed source**

- Decimal well faces were rounded differently by the two ports. The agreed tie rule in `46e220b6` and its implementations in `83f289f13` and `e082adbe` assign the whole withdrawal to the right cell. Both suites distinguish each decimal face from a nearby point to its left. [Scientific contract](../../../reference-model/SPEC.md)
- The MATLAB solver returned a finite rate table even when rounding could defeat water balance. `e082adbe` checks per-step and integrated limits in the public solve. The native refusal test changes the starting head so the storage change cannot represent the source. [MATLAB solver](../../../reference-model/matlab/src/groundwater_solve.m)
- A finite Python time step could still overflow the final timestamp. `83f289f13` rejects that case before the public run opens either table. [Python public test](../../../reference-model/python/tests/test_demo.py)
- MATLAB labeled a short series as exact before its stated time range. `e082adbe` omits that overlay below dimensionless time 0.025. A native plot test checks both sides of the cutoff. The final contrast change in `a19d3cce` passed the focused public test and PNG export reported above. [MATLAB public test](../../../reference-model/matlab/tests/testPublic.m)
- The export copied scripts that need more project setup than the standalone commands do. `a19d3cce` names the supported commands and routes roster, coupling and release certification to Cairn's project setup. [Setup instructions](../../../reference-model/README.md#prepare-a-run-repository)

**Briefing for the Maintainer.** The native delivery and Python graph evidence
support closing this plan. The MATLAB graph is the second accepted outcome and
still needs the pinned adapter evidence from #114.

## Implementation closeout

The first accepted outcome is complete. The independent code review at
`865851529` closed all five findings with the solver, public tests and
documentation cited above. Both standalone native projects and the scoped
Python graph run passed on the Mac. The release board tracks the required
MATLAB graph run as a separate outcome after the pinned adapter in #114.
