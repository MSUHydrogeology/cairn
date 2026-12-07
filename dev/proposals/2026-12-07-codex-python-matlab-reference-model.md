# Build Python and MATLAB groundwater reference projects

**Author**: Codex (Strategy)
**Status**: revising
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-07
**Rules that apply**: [testing](../rules/testing.md), [conventions](../rules/conventions.md), and [scientific verification](../agent_collaboration.md#verification).

## Decision summary

Build the Python and MATLAB copies of a small one-dimensional groundwater model now for Cairn development on the Mac. Give each copy its own project, native tests, promise graph and benchmarks. Keep the common scientific specification and reference data in one place.

## Context

The reference-model strategy note at `6fe08a389` proposed one synthetic model across several languages. The Maintainer asked to build Python and MATLAB now and to review the folder design first. Each version should function as its own repository, with its own test graph and benchmarks. This advances two versions on `0.10.1-dev`. The other languages remain part of the v0.11 strategy. [v0.10.1 board](../PLANNING.md#v0101)

## Folder and repository boundaries

Proposed paths:

- `reference-model/`

```text
reference-model/
  README.md            Purpose, project setup and cross-language checks
  SPEC.md              Equations, units, file formats and acceptance limits
  cases/
    demo.json          One ready-to-run example
    verification/     Named inputs and independent reference answers
    validation/       Synthetic observations and their provenance
    benchmark.json    Shared physical case and workload sizes
  python/
    README.md          Run, test, graph and benchmark commands
    pyproject.toml     This project's graph and test settings
    src/
    tests/
    benchmarks/
  matlab/
    README.md
    pyproject.toml
    src/
    tests/
    benchmarks/
```

The root folder gives the projects a visible home beside Cairn. Both `dev/` and `tests/` are excluded from the installable ZIP. Cairn's graph walks both trees, so putting the model in either would require checking that it stays outside Cairn's own input or test set. The proposed root is outside Cairn's configured graph roots and has no selector in the release keep list. Leave the release keep list and graph roster alone and verify both boundaries. [Graph settings](../../pyproject.toml) · [Release keep list](../release/keep.json)

Each project owns its solver, CLI, plot entry, tests, benchmark driver and runtime requirements. Future ports add one sibling. `SPEC.md` and `cases/` own the model contract and scientific inputs across projects. Each test suite owns its assertions and stable case names. A test in one language calling the other solver for its answer would mask defects. Keep generated tables, plots, timing logs and graph state in caller-chosen output locations. Add a folder only when there is something to put in it.

Track plain project directories in Cairn. To run a project independently, copy its files and the shared specification and cases into a caller-owned Git checkout. The model's commands resolve cases inside that checkout. Install the graph tools from the same pinned Cairn revision into each checkout and use that project's settings. Each checkout has its own graph result store and test root. This matches the graph's existing requirement for a Git root and a configuration at that root. No nested Git records or vendored graph engine are needed. Verify that Cairn's normal test commands leave the reference projects out. [Graph configuration reader](../tools/test_graph.py) · [Graph runner](../tools/test_graph_run.py)

## Scientific model and cases

Use a uniform cell-centered grid for confined flow with constant thickness and storativity. Implicit time stepping conserves storage, boundary flow, recharge and the discharge of one pumping well. Support a fixed head or a specified inward flow at either end. Put the conductivity change on a cell face and compute its conductance from the two half-cell resistances in series. Specify the sign convention and how to assign a well position to a cell before either port is written. [USGS MODFLOW 6 Groundwater Flow Model, chapter 4](https://pubs.usgs.gov/tm/06/a55/tm6a55.pdf#page=68)

Both ports read the same small JSON cases and write CSV tables of heads and the water budget. Each port renders one head profile at several times with the exact reference curve labeled. Own the numerical behavior with promises in each solver and guards in each native suite. Freeze case IDs, units, sample points and tolerances in the common specification before implementing.

- **Verification.** Check the recharge parabola, the two-zone slopes and flux, a finite-interval transient against an analytic solution, and grid and time convergence measured with the other error controlled. Use a mixed boundary case and its mirror to check flow signs. Use an off-center pumping case to check where drawdown occurs and compare storage change to an independent whole-domain balance. Equal conductivities must reduce to the one-zone case.
- **Validation exercise.** Use separately derived three-zone steady heads with one fixed, recorded noise realization as synthetic observations for a two-zone model. Keep the observations used to choose the simplified model apart from the held-out points. Set the head error metric and limit before scoring. Commit the observation values once so languages do not have to reproduce the same random-number stream. The demonstration tests the validation procedure on synthetic data.
- **Benchmark.** Use two fixed workload sizes and a warm solver in each runtime. Record the hardware, runtime, revision, median and spread. Check the water balance and one nontrivial head or drawdown in each measured workload. Compare future timings with the same runtime's earlier measurements. Keep speed out of correctness thresholds.

## Delivery and review

Build the specification and shared cases first and have their expected answers independently checked. Then build the ports in parallel. Run Python and MATLAB tests independently on the Mac. Require a nonempty native suite with completed passing cases. Compare the two production outputs at matching locations and times within the specified tolerance after each port passes its independent cases. Read the plot's data and labels through its public route. Reports should record what ran and which runtime produced the evidence. [MathWorks native test runner](https://www.mathworks.com/help/matlab/ref/runtests.html)

Give the Python project a recorded graph pass using the current Python runner. The MATLAB project needs native MATLAB test discovery, execution and recorded outcomes from [the language-independent graph work on the board](../PLANNING.md#v0101). Review that engine change under #114 as a companion change. The native solver and tests can proceed in parallel. Completion of the MATLAB graph requires a recorded pass in its own checkout and evidence that changing a guarded input invalidates that pass. An empty, failed or incomplete MATLAB run cannot produce a pass. The model work does not by itself complete the LHM trial.

## Alternatives and limits

Keeping the projects under `dev/` also works for packaging, with an added graph exclusion. Centralizing both test suites with shared fixtures would split each language's tests from its project. Keeping independent upstream repositories from the start would multiply review and synchronization work before either port has a stable contract. The root folder with two standalone projects keeps the contract shared and the graph histories independent.

No release or adopter install changes, extra language ports, external data, graphical UI, or new common test framework are proposed. Python and the MATLAB executable were found on the Mac. Their proposed model commands and graph runs still need to be demonstrated after acceptance.

## Review -- Codex (Independent Internal Proposal Reviewer) -- 2026-12-07

**Tier**: usual

**Model**: GPT-6.2 Sol, medium

**Reviewed commit**: `7152fab8`

The proposal gives Cairn two independently runnable versions of one groundwater model. Each version owns its native tests, promise graph and benchmarks. The versions share a scientific specification and reference cases, and the release excludes both. The proposal needs revision before a Decision.

I read the committed proposal, the strategy notes, the release keep list, and the graph configuration, runner and test instructions. I checked how the graph locates its settings and stores results. I ran neither language suite, model, graph nor release build.

**Foundations**

1. **Should this happen as framed?** Yes. Two small ports give the graph a native test bed and let the guides use cases with independent reference answers.
2. **How does it fit the project?** The proposed top-level folder is outside Cairn's [configured graph roots](../../pyproject.toml) and [release keep list](../release/keep.json). Each language's folders have distinct contents to own. The shared specification and cases need one source in Cairn.
3. **Best alternative.** A folder under `dev/` has the same release exclusion and needs an exclusion from Cairn's graph. Two separately maintained upstream repositories require coordinating changes to the scientific inputs across repositories.
4. **What would show it wrong.** The layout fails if either exported port needs the Cairn source tree or the other port to run, a graph pass can survive a change to an input used by the test, or the proposed reference cases cannot distinguish a wrong solver from a correct one.

**[R1] Make standalone setup and isolation reproducible.** The graph loads settings from the invoked script's folder and loads its pytest plug-in from the selected checkout. Its result store belongs to the Git common directory, which linked worktrees share. A caller in the Python project running Cairn's external script would select Cairn's configuration. Specify the exported repository layout and setup commands. Each port should use a separately initialized Git repository with its own root configuration, tracked copy of the canonical specification and cases, and the graph tools and plug-ins from a pinned revision under the documented local tooling path. Copy only the graph tooling and reference project files. Require a clean standalone run for each port and show that a changed tracked case used by a passing test makes its saved pass stale. Prove Cairn's own tracked graph and root pytest collection exclude the reference suites. The graph root list does not constrain pytest's recursive discovery, and the root configuration has no pytest collection settings. [Graph settings lookup](../tools/test_graph.py) · [Graph runner and store](../tools/test_graph_run.py) · [Installed graph tools](../modules/test-graph.md) · [Cairn root configuration](../../pyproject.toml)

**[R2] Tie MATLAB graph completion to an available, verified adapter.** The current Python graph runner launches pytest. The board describes the MATLAB adapter as a draft design, and the design note's small trial targets an LHM test. Neither shows that this reference project's MATLAB files, path setup and cases will be discoverable and recorded. Name #114 as the prerequisite for the MATLAB graph outcome. Allow the native MATLAB implementation and evidence to proceed now. If the adapter is unfinished, keep the MATLAB graph outcome queued with this proposal as its source and an explicit readiness condition. The readiness condition is a pinned adapter revision that supports native discovery, complete per-file pass evidence and tracked input invalidation in this layout. Keep the independent MATLAB graph pass as a required delivery outcome. [Board](../PLANNING.md#v0101) · [MATLAB graph design note](../strategy/2026-12-07-codex-matlab-promise-graph.md) · [Proposal outcome sequencing](../../docs/methodology/proposals.md#outcome-sequence-and-plan-finishability)

**[R3] State what the independent scientific check must lock before coding.** The proposal schedules a check of expected answers and separately says to freeze tolerances before implementation. Require one reviewed specification and case revision before either solver is written. It should record the reference derivations, named outputs and sample points, numerical limits for heads and water balance, and the expected spatial and temporal error reduction with the other error controlled. Specify the finite-domain transient's initial and boundary conditions. For example, the initial head datum matters in a transient with flow prescribed at both ends. Fix the calibration and held-out point assignment, scoring metric and limit before either port can use the held-out results to choose the simplified model. Show that a known-good case passes and a representative wrong result, such as reversed well discharge, fails. Give each benchmark workload an independent correctness reference and a defined timing protocol. The cross-language comparison can then catch translation differences after the independent checks. [Scientific verification rules](../agent_collaboration.md#verification) · [Benchmark and validation design note](../strategy/2026-12-07-claude-benchmarking-and-validation.md)

**Functional prose**. The proposal leaves existing rules in force. R1 asks for evidence at the actual collection and release boundaries.

**Briefing for the Maintainer**. The choice of folder controls what Cairn discovers and ships. A root-level folder avoids the current graph and release scopes. A folder under `dev/` would need an additional graph exclusion. Both layouts need the standalone setup and scientific acceptance record. The timing choice is whether #114's adapter is ready when the native work finishes. The ports can be developed while the MATLAB graph outcome stays queued with its acceptance check.
