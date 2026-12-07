# Plan: Build the Python and MATLAB groundwater reference projects

**Source proposal**: dev/proposals/archive/2026-12-07-codex-python-matlab-reference-model.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-07
**Rules that apply**: [testing](../rules/testing.md), [conventions](../rules/conventions.md), and [scientific verification](../agent_collaboration.md#verification).

## Build summary

Deliver two independently runnable native groundwater projects and a recorded Python graph pass on the Mac.

## What exists

Cairn's graph can select and record Python tests in an independent Git repository. Its test root and file-key rules govern the Python project. The existing release keep list stays unchanged. The chosen Mac run location has no reference repos yet. Python 3.13.13 is present. MATLAB R2026a is installed, but starting it returned Licensing Error 10, an expired license. Continue the independent work and leave native MATLAB verification open until a licensed runtime is available.

## The work

Proposed paths:

- `reference-model/`

1. **Scientific contract.** Commit the root specification and shared cases first. Freeze the model units and JSON/CSV contract, discretization and signs, each independent oracle, observation split and preprocessing, scientific tolerances, refinement ratios and benchmark acceptance. The specification includes the domain-edge correction for the discrete recharge parabola and uses the analytic finite-interval transient for convergence. An independent reader checks the mathematical answers, numerics and negative control before either solver is written.
2. **Native projects.** Build Python and MATLAB in separate, sibling source folders. Each gets a solver, a public run and plot entry, native tests and benchmarks, its own project settings and instructions. Both consume the same committed cases with local paths, use the agreed tables and keep timing on each runtime's own baseline. The ports can be written in parallel after the scientific check. Test graph guards name only the source and the case data a test actually uses. Maintain at least two independently guarded Python test-file groups for the stored-result control.
3. **Standalone runs and evidence.** In the root README, give the reproducible source-to-run steps and scope of the graph module export. Initialize the two chosen local Git repositories independently, copy the corresponding source and scientific cases from an exact Cairn revision, and copy the graph module and necessary core helpers at a pinned revision. Keep user work outside those two destinations out of the operation and avoid overwriting a pre-existing unrelated repository. Use temporary locations outside tracked paths for tables and plots. Retain the recorded graph in the designated Python run repository. Add the archived-proposal links and outcome status to the release board once implementation has evidence.

## Scope check

The [accepted proposal](../proposals/archive/2026-12-07-codex-python-matlab-reference-model.md) has two outcomes. This plan covers both native projects and the Python graph. The MATLAB graph remains a required second outcome queued against a pinned, verified [#114 adapter](../PLANNING.md#v0101). Native MATLAB tests are part of this plan and depend on a licensed runtime. This plan changes no Cairn release packager, graph engine, adopter install or root test configuration. It adds no other port and no external data.

## Shown working

- Check the shared mathematical controls before implementation and record a discriminating planted error. Run both native suites independently in their run repositories on the Mac. Require a nonempty completed pass in each. Run both public commands, verify the plot's reference series and axis labels, and compare all requested head and budget fields across languages within the specified tolerances after independent checks. Run each benchmark driver at two fixed sizes with its nontrivial correctness checks and record runtime, case count, timings and conditions.
- Use the current Python tools in the independent repository to select named tests, run a scoped file batch and record green status. In a reversible verification commit within that run repository, change a tracked case used by one test file and demonstrate that file becomes stale while an unrelated file stays green. Revert the verification edit without disturbing user data. Confirm the run repos have different Git common directories.
- Verify that the release keep list and Cairn's named graph collection exclude the model. Check the new Markdown links and claims and scan the model's new prose directly using the existing content scanner. Verify the tracked-tree marker checks under their existing rule. Compare the committed changes through the graph coverage command and record scoped limits. Capture the Cairn revision, tool pin, runtime versions and counts for each executed check. Keep the plan open if native MATLAB evidence is missing.

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
