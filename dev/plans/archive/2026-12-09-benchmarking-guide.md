# Plan for the benchmarking guide

**Source proposal**: dev/proposals/archive/2026-12-07-claude-benchmarking-guide.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/planning-board.md`, `dev/rules/working-agreements.md`

## Build summary

Ship an optional guide that helps scientific projects design and interpret their own benchmarks.

## What exists

- [Groundwater reference specification](../../../reference-model/SPEC.md#benchmarks) and [command table](../../../reference-model/commands.json). All ten ports share two fixed workloads, 128 cells × 32 steps and 512 × 128. The timed interval covers the in-memory solve and result collection. The benchmark checks head, storage and water balance against independent references and reports five individual wall times plus their median and range. The specification records one warm-up as a choice for this exercise. The archived [shared CLI plan](2026-12-09-reference-model-shared-command-cli.md) records a successful ten-language benchmark run on macOS. I read the specification, workload and command table and did not rerun the ten languages.
- The [reference model's idiomatic pass](2026-12-09-reference-model-idiomatic-pass.md) records how a data representation changed MATLAB's fixed overhead and how short runs limited what the measurements could distinguish. I also read modflow_tools' benchmark README and baselines page in its benchmarks directory. They document separate wall time and traced Python allocation measurements and a tracked baseline with revision and environment. No adopter timings were repeated.
- The [design note](../../strategy/2026-12-07-claude-benchmarking-and-validation.md#research-the-guides-draw-on) lists the research. The scientific-operator guide already gives the full private run-record pattern. The install module mappings and discovery table already describe independently selectable modules.

## The work

1. **Guide.** Write about 400 words in `templates/modules/team-gated/benchmarking.md` around the claim, case, method, comparison and record. Help the adopter choose a scientific workload and fixed inputs or a recorded seed, vary a meaningful size, and check a known answer outside the timed interval. Record failures and exclude their timings from the speed comparison. Explain what a synthetic workload cannot establish about real workloads. Name the timing boundary and help the reader decide whether to include setup, file I/O or runtime startup. Separate wall time from peak memory and name what the memory tool counts.
2. **Comparison.** Help the adopter choose between component and whole-model measurements, choose and record a reference machine, record the runtime, settings and revision, and compare like with like. Explain warm-up, repeated runs, run-to-run spread and avoiding concurrent loads. For an expensive one-off, record one sample and the spread of comparable step times if available. That spread describes variation within the run. Ask the project when to run benchmarks relative to validation and how to flag a change given measured noise. Flags are advisory and the developer reports them for the Maintainer to weigh. Use modflow_tools' 25% warning as one project's example. Keep a compact record shape in the guide, raw results outside Git and test folders, and only shareable headline measurements in the tracked baseline.
3. **Install and offer.** Register `benchmarking` in the existing module mapping and discovery table in `install/_scaffold/config.py`. The generic optional-module guidance in `dev/agent_collaboration.md` routes agents to the source when a task reveals a concrete need. Add a short source pointer in `install/BOOTSTRAP.md` and a conditional pointer in the scientific-operator guide. Name the offer signals there: a benchmark folder or marker, or a change or plan that states a speed or memory effect. Keep the general module catalogue and explicit adoption route, with no new trigger detector. Update the Unreleased changelog at closeout.

## Scope check

The accepted structure and offer trigger stand. The only new shipped content is the guide, the module registration and discoverability, and the scientific-operator pointer. This changes descriptive guidance and its packaging. It adds no project rules, benchmark tool, benchmark gate, or graph behavior. Use the existing reference model to check the prose. Separate examples, new model cases and benchmark studies are outside this pass.

## Shown working

- Read the full texts cited in the guide before relying on them. Use the design note's sources for reproducibility, warm-up, bias and choosing repeats. Check claims and any quoted adopter figure against the original source. Use the reference model's correctness checks and timing boundary to check whether the instructions lead to a repeatable design. Give the reader choices supported by the evidence rather than importing the reference model's run counts or a project's review threshold.
- Use `python install/scaffold.py --manifest --config <profile>` with and without the module to verify the intended destination and absence from the default selection. Follow the offer guidance for an adopter with only a benchmark marker, one with no signal and one with only scientific-operator installed. Confirm an explicit scratch adoption writes the guide and updates inventory and lock. Check the installer integrity and existing module fidelity coverage. Run the standing claim, link, snippet and neutrality checks under Cairn's Python 3.13. The guide adds no timing test to Cairn.

## Plan costs

Overall coverage is unknown. Recent attribution recovery was partial. 12744 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| archive | gpt-6.2-sol | high | 6 | 147692.4 | none | unknown |
| code-review-response | gpt-6.2-sol | high | 14 | 334316.8 | none | unknown |
| implementation-closeout | gpt-6.2-sol | high | 4 | 89758.4 | none | unknown |
| 1-guide-and-install | gpt-6.2-sol | high | 13 | 297012.8 | none | unknown |
| plan-review-response | gpt-6.2-sol | high | 4 | 99132.8 | none | unknown |
| open-plan | gpt-6.2-sol | high | 14 | 234157.6 | none | unknown |

Commits: 7 before the archive commit (changed the plan or name it).

## Plan review — Codex GPT-6.2 Sol (Internal) — 2026-12-09

**Verdict. Revise two points.** I read commit `44c0c566a` and checked the accepted proposal, the reference specification, the Python benchmark and the recorded ten-language run, plus the installer and adopter offer guidance. I ran no benchmark, install or test.

**Foundations**

1. **What already exists?** The module mapping installs one page on explicit selection. The existing optional-module guidance in `dev/agent_collaboration.md` already tells agents to check a verified Cairn source when a task reveals a need.
2. **Is the arc complete?** The plan needs to show how an adopter without the scientific-operator module encounters the offer when a benchmark marker or performance claim appears.
3. **Is there a simpler set?** Use the existing module mapping and guide discovery, with a scoped scratch adoption and the prose checks. A benchmark suite or an installer detector adds no evidence for this guide.

1. **The trigger needs a reachable instruction.** The scientific-operator precedent pairs `onboarding_optional_modules` in `install/_scaffold/install.py` with an installed offer section in `templates/core/dev/rules/README.md`. Copying only the board filter leaves a project without scientific-operator with no trigger-specific route from that pointer. Editing installer behavior or adding a rule also goes beyond the accepted proposal's text and manifest entries. Name the generic optional-module guidance as the route and identify the source page an agent can consult from an adopter checkout. Preserve catalogue availability and distinguish it from an offer made on observed evidence. Check a project that has only a benchmark marker, a project with no trigger and a scientific-operator-only install where the optional pointer must make sense.
2. **State what a flagged result means.** The accepted proposal's part 4 makes a speed or memory threshold advisory. Its first Maintainer addition asks the project to name its reference machine and decide when to benchmark relative to validation. Step 2 should state each point explicitly. Step 1 should also say what happens when the correctness check fails. The Python reference benchmark raises before returning a report if a result fails its known-answer check. The guide should exclude that timing from comparisons and record why.

**Maintainer briefing.** The measurement method follows the shared protocol and leaves the science choices with adopters. The open point is where an adopter discovers the offer. The existing point-of-need guidance can carry it if the source description names the trigger and remains discoverable without scientific-operator.

## Plan review response — Codex — 2026-12-09

Both findings are addressed above. The source pointer makes the offer discoverable even when the Operator guide is absent. The comparison records advisory performance flags and keeps failed solves out of the timing comparison. The project chooses its reference machine and the order of the two activities.

## Implementation closeout — Codex — 2026-12-09

Commit `901d6d35c` adds the guide, discovery and registration. The guide uses the 25% advisory example verified in modflow_tools' benchmark comparison documentation, with the project unnamed to satisfy template neutrality. I checked manifest selection and omission, ran a scratch scientific-operator-only install followed by explicit benchmarking adoption, and verified installed content, inventory and lock integrity. The existing benchmarking adoption case and roster test passed (2 tests, macOS, Cairn Python 3.13). Scoped prose, claim, link and snippet checks passed. The neutrality gate flagged three vendor names in the existing session-routines text and none in this change. I ran no model or performance measurement.

The pre-commit hook reported another agent's changelog claim after the last overlap check. I checked the resulting commit's changelog diff. It contains only this guide's entry.

## Code review response — Codex — 2026-12-09

The guide now asks projects to run benchmarks separately from routine correctness tests and states that speed and memory flags are advisory. The change is prose only and meets the finding in `eeeda62c`.

## Code review — Codex GPT-6.2 Sol (Internal) — 2026-12-09

**Verdict. Revise one paragraph.** I read the product at `901d6d35c`, the accepted proposal, and the verification record at `f09d4470`.

**Foundations**

1. **What already exists?** The guide uses the existing optional-module mapping, discovery table and adoption path. Its fixed-workload and independent-answer advice matches the reference benchmark's design.
2. **Is the arc complete?** The manifest and scratch-adoption evidence cover both selection and omission. Point-of-need discovery is available without the Operator module through the optional-module guidance and the bootstrap page.
3. **Is there a simpler set?** The roster and the added parameter for the existing first-adoption test cover the new registration. The test's prior cases and assertions are unchanged. The guide adds no executable check.

**Finding. Keep timing runs separate from routine tests.** The accepted proposal keeps benchmarks outside the test graph and uses their thresholds as advisory flags. In `templates/modules/team-gated/benchmarking.md` at lines 37 to 49, a reader learns to report flagged results and put raw output outside the test folders. That leaves the timing run itself open to being added to routine tests as a gate. Add “Run benchmarks separately from routine correctness tests. Use timing and memory thresholds as review flags.” This is a prose fix.

**Maintainer briefing.** The guide and its optional install path are present. One sentence pair can carry the agreed boundary into the adopter guide. I reviewed the recorded manifest and adoption checks and did not repeat them or run the model. Live adopter use of the guide remains unobserved.
