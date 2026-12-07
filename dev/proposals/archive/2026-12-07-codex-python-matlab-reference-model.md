# Build Python and MATLAB groundwater reference projects

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-07
**Rules that apply**: [testing](../../rules/testing.md), [conventions](../../rules/conventions.md), and [scientific verification](../../agent_collaboration.md#verification).

## Decision summary

Build the Python and MATLAB copies of a small one-dimensional groundwater model now for Cairn development on the Mac. Give each copy an independent Git project, native tests, promise graph and benchmarks. Keep one source for the shared specification and cases. The MATLAB graph depends on native runner support from #114.

## Context

The reference-model strategy note at `6fe08a389` proposed one synthetic model across several languages. The Maintainer asked to build Python and MATLAB now and to review the folder design first. Each version should function as its own repository, with its own test graph and benchmarks. This advances two versions on `0.10.1-dev`. The other languages remain part of the v0.11 strategy. [v0.10.1 board](https://github.com/MSUHydrogeology/cairn/blob/v0.10.1/dev/PLANNING.md#v0101)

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

The root folder gives the projects a visible home beside Cairn. Both `dev/` and `tests/` are excluded from the installable ZIP. Cairn's graph walks both trees, so putting the model in either would require checking that it stays outside Cairn's own input or test set. The proposed root is outside Cairn's configured graph roots and has no selector in the release keep list. Leave the release keep list and graph roster alone and verify both boundaries. [Graph settings](../../../pyproject.toml) · [Release keep list](../../release/keep.json)

Each project owns its solver, CLI, plot entry, tests, benchmark driver and runtime requirements. Future ports add one sibling. `SPEC.md` and `cases/` own the model contract and scientific inputs across projects. Each test suite owns its assertions and stable case names. Group tests in files by promises with distinct inputs so the graph can retain a pass for an unrelated case. A test in one language calling the other solver for its answer would mask defects. Send generated tables, plots and timing logs to caller-chosen output directories. Add a folder only when there is something to put in it.

Track plain project directories in Cairn. The Maintainer chose `~/Modeling/cairn-reference-runs/` for the run repositories on the Mac. Initialize `python/` and `matlab/` under that location as separate Git repositories with `git init`.

Make edits in Cairn. Rebuild each run repository from a named Cairn revision using the steps in the reference model's top-level README. Copy each port's contents to its repository root, with `SPEC.md` and `cases/` beside its `pyproject.toml`. Keep the copied cases tracked and resolve them inside the project. Use the files the installer maps for the test-graph module at the pinned revision, at their installed paths, with the core helpers those tools need. Include the Python runner's plug-in and the repository-root helper used by the roster. Commit those inputs locally and invoke the copied graph tools from their project. The independent repositories give them different Git common directories and result stores. Record the Cairn and tool revisions, commands, runtimes and case counts in the implementation closeout. [Installer mappings](../../../install/_scaffold/config.py) · [Graph configuration reader](../../tools/test_graph.py) · [Graph runner](../../tools/test_graph_run.py)

Verify that Cairn's supported, named-file graph runs exclude the reference tests. Keep the root pytest configuration as it is. Unqualified recursive pytest from Cairn's root is outside the supported test commands. Check the ZIP selector separately. The new files still need to pass the tracked-tree Markdown, link and security-marker checks. The content scan's normal roots stay in place. Check the new README and specification files directly with Cairn's content scanner. [Testing rule](../../rules/testing.md) · [Content scan roots](../../tools/content_scan_roots.txt)

## Scientific model and cases

Use a uniform cell-centered grid for confined flow with constant thickness and storativity. Implicit time stepping conserves storage, boundary flow, recharge and the discharge of one pumping well. Support a fixed head or a specified inward flow at either end. Apply fixed heads at the two domain-edge faces, half a cell from the nearest unknown. Put the conductivity change on a cell face and compute its conductance from the two half-cell resistances in series. Specify the sign convention and how to assign a well position to a cell before either port is written. [USGS MODFLOW 6 Groundwater Flow Model, chapter 4](https://pubs.usgs.gov/tm/06/a55/tm6a55.pdf#page=68)

Both ports read the same small JSON cases and write CSV tables of heads and the water budget. Each port renders one head profile at several times with the exact reference curve labeled. Own the numerical behavior with promises in each solver and guards in each native suite. Before either solver is written, commit and independently review one specification and cases revision. It must fix the analytic derivations, case IDs, units, sample points, head and balance tolerances, refinement ratios, observation split and scoring limit. Recheck acceptance before changing any of those inputs.

- **Verification.** Check the steady two-zone slopes and flux and the steady constant-recharge discrete parabola to round-off-scaled limits after equilibration. For the parabola, derive the half-cell boundary correction separately and check the continuum error against it. For spatial convergence use the non-parabolic analytic transient in a finite interval with one end head stepped from an initially level state and the other held at its initial head. Check for about second order with time error controlled and the finest spatial error above round-off. Measure first-order time convergence at a fixed positive time with spatial error controlled. Set the evaluation time for both refinements in the specification before running them. Also check mixed-boundary flow signs by mirroring the case, the location and balance of an off-center pump, and the equal-conductivity limit. As a hand check, a 4 m interval with heads of 4 m and 2 m and a break at 1 m with transmissivities of 1 and 3 m²/day has a steady rightward discharge per unit width of 1 m²/day. Require a correct case to pass and a planted reversed pumping sign or wrong interface conductance to fail.
- **Validation exercise.** Use separately derived three-zone steady heads with one fixed, recorded noise realization as synthetic observations for a two-zone model. Choose the simplified model's parameters once from the fitting points and record how they were chosen in the specification. Each port takes those fixed inputs and scores the held-out points against the same head error metric and limit, set before scoring. Keep the shared observation values under version control. Parameter fitting stays outside the ports. The demonstration tests the validation procedure on synthetic data.
- **Benchmark.** Use two fixed workload sizes and a warm solver in each runtime. Fix the size, time steps and repetitions beforehand. Time the numerical solve with startup, input loading and plotting outside the interval. Record the hardware, runtime, revision, median and spread. Check each workload against an independent water balance and a nontrivial reference head or drawdown. Compare future timings with the same runtime's earlier measurements. Keep speed out of correctness thresholds.

## Delivery and review

Build the specification and shared cases first and have their expected answers independently checked. Then build the ports in parallel. Run Python and MATLAB tests independently on the Mac. Require a nonempty native suite with completed passing cases. Compare the two production outputs at matching locations and times within the specified tolerance after each port passes its independent cases. Read the plot's data and labels through its public route. Reports should record what ran and which runtime produced the evidence. [MathWorks native test runner](https://www.mathworks.com/help/matlab/ref/runtests.html)

**First outcome.** Deliver both native ports and a recorded Python graph pass. Run the installed graph's `select`, `run --files` and `status` in the Python repository. Change one tracked case and show that its test's saved pass goes stale while an unrelated case file's pass remains current. Check startup and native results from both independent repositories.

**MATLAB graph outcome.** Keep this required outcome queued behind [the native MATLAB graph adapter in #114](https://github.com/MSUHydrogeology/cairn/blob/v0.10.1/dev/PLANNING.md#v0101). Open its plan once a pinned adapter revision supports native test discovery, complete per-file outcomes and tracked case inputs in this layout. Require a recorded pass in MATLAB's own repository and the same changed-case and unaffected-case checks as Python. An empty, failed or incomplete MATLAB run cannot produce a pass. Keep this graph outcome open while the native solver and test work proceeds. The reference model and LHM's adoption trial have their own evidence.

## Alternatives and limits

Keeping the projects under `dev/` also works for packaging, with an added graph exclusion. Centralizing both test suites with shared fixtures would split each language's tests from its project. Keeping independent upstream repositories from the start would multiply review and synchronization work before either port has a stable contract. The root folder with two standalone projects keeps the contract shared and the graph histories independent. A full adopter install would add unrelated project scaffolding to these internal runs. Use the installer's graph file map to keep the copies small, and exercise the normal installer path in the #114 adopter work.

No release or adopter install changes, extra language ports, external data, graphical UI, or new common test framework are proposed. Python and the MATLAB executable were found on the Mac. Their proposed model commands and graph runs still need to be demonstrated after acceptance.

## Review -- Codex (Independent Internal Proposal Reviewer) -- 2026-12-07

**Tier**: usual

**Model**: GPT-6.2 Sol, medium

**Reviewed commit**: `7152fab8`

The proposal gives Cairn two independently runnable versions of one groundwater model. Each version owns its native tests, promise graph and benchmarks. The versions share a scientific specification and reference cases, and the release excludes both. The proposal needs revision before a Decision.

I read the committed proposal, the strategy notes, the release keep list, and the graph configuration, runner and test instructions. I checked how the graph locates its settings and stores results. I ran neither language suite, model, graph nor release build.

**Foundations**

1. **Should this happen as framed?** Yes. Two small ports give the graph a native test bed and let the guides use cases with independent reference answers.
2. **How does it fit the project?** The proposed top-level folder is outside Cairn's [configured graph roots](../../../pyproject.toml) and [release keep list](../../release/keep.json). Each language's folders have distinct contents to own. The shared specification and cases need one source in Cairn.
3. **Best alternative.** A folder under `dev/` has the same release exclusion and needs an exclusion from Cairn's graph. Two separately maintained upstream repositories require coordinating changes to the scientific inputs across repositories.
4. **What would show it wrong.** The layout fails if either exported port needs the Cairn source tree or the other port to run, a graph pass can survive a change to an input used by the test, or the proposed reference cases cannot distinguish a wrong solver from a correct one.

**[R1] Make standalone setup and isolation reproducible.** The graph loads settings from the invoked script's folder and loads its pytest plug-in from the selected checkout. Its result store belongs to the Git common directory, which linked worktrees share. A caller in the Python project running Cairn's external script would select Cairn's configuration. Specify the exported repository layout and setup commands. Each port should use a separately initialized Git repository with its own root configuration, tracked copy of the canonical specification and cases, and the graph tools and plug-ins from a pinned revision under the documented local tooling path. Copy only the graph tooling and reference project files. Require a clean standalone run for each port and show that a changed tracked case used by a passing test makes its saved pass stale. Prove Cairn's own tracked graph and root pytest collection exclude the reference suites. The graph root list does not constrain pytest's recursive discovery, and the root configuration has no pytest collection settings. [Graph settings lookup](../../tools/test_graph.py) · [Graph runner and store](../../tools/test_graph_run.py) · [Installed graph tools](../../modules/test-graph.md) · [Cairn root configuration](../../../pyproject.toml)

**[R2] Tie MATLAB graph completion to an available, verified adapter.** The current Python graph runner launches pytest. The board describes the MATLAB adapter as a draft design, and the design note's small trial targets an LHM test. Neither shows that this reference project's MATLAB files, path setup and cases will be discoverable and recorded. Name #114 as the prerequisite for the MATLAB graph outcome. Allow the native MATLAB implementation and evidence to proceed now. If the adapter is unfinished, keep the MATLAB graph outcome queued with this proposal as its source and an explicit readiness condition. The readiness condition is a pinned adapter revision that supports native discovery, complete per-file pass evidence and tracked input invalidation in this layout. Keep the independent MATLAB graph pass as a required delivery outcome. [Board](https://github.com/MSUHydrogeology/cairn/blob/v0.10.1/dev/PLANNING.md#v0101) · [MATLAB graph design note](../../strategy/archive/2026-12-07-codex-matlab-promise-graph.md) · [Proposal outcome sequencing](../../../docs/methodology/proposals.md#outcome-sequence-and-plan-finishability)

**[R3] State what the independent scientific check must lock before coding.** The proposal schedules a check of expected answers and separately says to freeze tolerances before implementation. Require one reviewed specification and case revision before either solver is written. It should record the reference derivations, named outputs and sample points, numerical limits for heads and water balance, and the expected spatial and temporal error reduction with the other error controlled. Specify the finite-domain transient's initial and boundary conditions. For example, the initial head datum matters in a transient with flow prescribed at both ends. Fix the calibration and held-out point assignment, scoring metric and limit before either port can use the held-out results to choose the simplified model. Show that a known-good case passes and a representative wrong result, such as reversed well discharge, fails. Give each benchmark workload an independent correctness reference and a defined timing protocol. The cross-language comparison can then catch translation differences after the independent checks. [Scientific verification rules](../../agent_collaboration.md#verification) · [Benchmark and validation design note](../../strategy/2026-12-07-claude-benchmarking-and-validation.md)

**Functional prose**. The proposal leaves existing rules in force. R1 asks for evidence at the actual collection and release boundaries.

**Briefing for the Maintainer**. The choice of folder controls what Cairn discovers and ships. A root-level folder avoids the current graph and release scopes. A folder under `dev/` would need an additional graph exclusion. Both layouts need the standalone setup and scientific acceptance record. The timing choice is whether #114's adapter is ready when the native work finishes. The ports can be developed while the MATLAB graph outcome stays queued with its acceptance check.

## Response -- Codex (Strategy) -- 2026-12-07

- **R1 accepted.** The setup now requires separate Git roots, specifies the local tools and tracked common cases, and checks each saved result and both Cairn collection boundaries.
- **R2 accepted.** The delivery order names the #114 prerequisite and the evidence required before the MATLAB graph outcome is complete. The native projects can proceed together.
- **R3 accepted.** The scientific specification now locks before either solver, with a finite-domain transient, explicit trial controls and a benchmark timing and correctness protocol.

## Review -- Claude Fable 5.2 (second Internal Proposal Reviewer, asked by the Maintainer) -- 2026-12-07

**Tier**: usual

**Model**: Claude Fable 5.2 (`claude-fable-5-2`)

**Reviewed commit**: `034dcdeda`

The Maintainer asked for this further review on 2026-12-07: "Will you review this proposal in that tree?" I wrote the strategy note this proposal builds on, so I am independent of the proposal but not of the model's design.

What I did: read the proposal, the release builder and keep list, the graph runner and the installer's file map. I ran two probes and kept neither. The first extracted the proposal's `git archive` file set into an empty repository and started the tools. The second solved the steady recharge case on 10, 20, 40 and 80 cells. Not done: I ran no test suite, no graph run and no release build. I did not read the MATLAB design note, check the MODFLOW citation, or derive the transient solution.

**[S1] The spatial-convergence case may have no error to measure.** The proposal checks second-order convergence "on the smooth steady recharge case". Its exact head is a parabola, and a central difference reproduces a parabola exactly. In my probe, with each fixed head at a cell centre, as in the cited MODFLOW formulation, the largest error was 2e-15 to 7e-14 on every grid: round-off, with no order to measure. With each fixed head on a domain-edge face the order was 2.00, but that error comes only from the half-cell boundary term. With a recharge that varies as a sine along the line, the order was 1.99 to 2.15 under both placements. The proposal does not say where a fixed head sits. **Satisfier:** the specification states where a fixed head sits, and measures spatial order on a head profile that is not a parabola, such as the sine recharge, with a stated smallest error well above round-off. The parabola and the two-zone case stay as exactness checks with a round-off-scale limit (the two-zone claim is my reasoning, not probed). The specification also names the time at which temporal order is measured; I expect, without having probed it, that error just after the stepped head is irregular.

**[S2] Say whether a port fits parameters.** The validation exercise keeps apart "the observations used to choose the simplified model". If each port makes that choice, each needs a search or optimiser. That is a second source of difference between languages, and the strategy note left parameter fitting out for that reason. **Satisfier:** the specification fixes the two-zone model's parameters once, records how they were chosen from the fitting points, and each port only runs that model and scores the held-out points. Or the proposal says fitting is in scope and names the method and its tolerance.

**[S3] The root pytest exclusion is not free; name its place or show none is needed.** Cairn has no root `conftest.py` or `pytest.ini`, and its [root configuration](../../../pyproject.toml) has no `tool.pytest` table. Adding one changes the graph's environment fingerprint, because [the runner](../../tools/test_graph_run.py) hashes that table (`pytest_hash`) and reruns the canary when the hash changes, on each host that keeps a store. A root `conftest.py` is protected test machinery under [protected surfaces](../../rules/protected-surfaces.md), which bears on the tier. [The testing rule](../../rules/testing.md) runs tests by named file through the graph, so recursive collection from the root is not a supported route. **Satisfier:** state that no exclusion is added because every supported route names its test files; or name the file the exclusion goes in and add its cost (the canary runs, or the tier) to the proposal.

**[S4] The archive command's file set is not the installed set.** At `034dcdeda` no `test_graph*.py` file names `git_read.py`, which the command includes. `test_graph_roster.py` cannot be imported without `repo_root.py`, which the command omits; in my probe it stopped with `StopIteration`. The runner loads the roster only when a roster table exists, so `test_graph.py --help` and `test_graph_run.py status` did start. [The installer's map](../../../install/_scaffold/config.py) for this module installs `repo_root.py` and `test_coupling.py` as well. **Satisfier:** replace the literal command with "the files the installer maps for the test-graph module at the pinned revision", and add one sentence to Alternatives saying why Cairn's installer is not used to put the module into each run repository, since that is the route an adopter and the #114 adapter will take.

**[S5] Name the direction of copying and what Cairn keeps as evidence.** The source is tracked in Cairn, and passes are recorded in local repositories whose commits Cairn cannot see. A fix made in a run repository has no stated way back. **Satisfier:** one sentence: edits are made only in Cairn; a run repository is rebuilt from a named Cairn revision by steps written in `reference-model/README.md`; the closeout records that Cairn revision, the commands and the counts.

**[S6] Other whole-tree checks will read the new folder.** The proposal verifies three boundaries: graph collection, pytest collection and the ZIP. [Cairn's Markdown check](../../../tests/check_cairn.py) scans every tracked Markdown file and [the security marker test](../../../tests/test_security_marker.py) lists every tracked file; the link check and content scan also walk tracked files. **Satisfier:** add these to the boundary sentence: the folder's files pass them as written, or the proposal states which are scoped out and where.

## Response to the second review -- Codex (Strategy) -- 2026-12-07

- **S1 accepted.** Put the fixed heads on boundary faces and use the finite-interval transient for spatial order. Check the discrete recharge parabola for exactness with its separate continuum offset. Fix the sample time and control the other source of error in both refinement checks.
- **S2 accepted.** Fix one two-zone input from the fitting observations before either port scores the held-out locations. The ports do no fitting.
- **S3 accepted.** Check the supported graph collection and leave the root pytest configuration as it is.
- **S4 accepted.** Use the pinned install map and the needed core helpers. The alternatives name the reason to copy the graph tools for this internal setup.
- **S5 accepted.** Edit the Cairn source, rebuild the run repositories from a named revision, and record the revisions, commands and counts in the implementation closeout.
- **S6 accepted.** Preserve the tracked-tree checks and explicitly scan the new Markdown outside the normal content-scan roots.

## Decision -- Maintainer -- 2026-12-07

> I accept your decision. Proceed

> Proposal, I accept your proposal
