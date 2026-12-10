# Plan: Audit test runtime and guard scope

**Source proposal**: dev/proposals/archive/2026-12-09-codex-test-runtime-and-guards.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`

## Build summary

Reduce repeated test time and unnecessary reruns where a bounded comparison shows a saving and preserves the existing promises.

## What exists

The [accepted audit proposal](../../proposals/archive/2026-12-09-codex-test-runtime-and-guards.md) records saved timings for 170 files at `d3d863a02`. The Python runner reports summed pytest phase time per file. The local run log also records elapsed run time. These describe different quantities, and neither supplies a comparable baseline for a changed subset on its own. The current graph can report guard coverage and selected files without starting tests. Read these records and public entry points before considering a test change. Add no audit tooling.

## The work

1. **Inventory.** At the starting commit, list every tracked test file in Cairn's configured graph roster. Match each file to its saved timing, commit, outcome and host where known. Mark the timing usable, stale or missing. A gap is meaningful if the missing figure could change which known cost the audit tackles or prevent a comparison of a proposed saving. Fill meaningful gaps from comparable saved passes first. For the rest, use results from existing scoped graph batches when they include the affected file, or name the smallest timing batch needed under the cumulative file and approval rules. The six-case and 12-minute limit governs the experiments in step 3. An unavailable comparable result stays visible in the inventory with its reason. Record the inventory or its totals and the named decisions here. Keep raw local outputs in scratch.
2. **Choose existing cases.** Inspect `tests/test_test_graph_port.py`, `tests/test_upgrade.py` and `tests/test_upgrade_module_additions.py`. Before timing, record at most six existing case names across those files, the promise each checks, and what setup, Git activity, process, install or host boundary it needs. Keep the graph's two-worker case on its real subprocess route and keep the existing linked-path refusals and native host scope. A possible test deletion goes in an audit finding with its test name and reason. Any removal needs a follow-on proposal that lists the tests and the applicable review. Every existing test stays in this experiment.
3. **Measure a performance question.** State the proposed fixture or invocation saving before running. Use a comparable passing measurement first. If it is missing, time the same named cases once on each of two isolated copies with matching interpreter, host, workers, fixture inputs and comparable load. Compare elapsed wall time separately from pytest phase time. Cap the combined experiment at 12 minutes of elapsed time, including both sides. Stop choosing new cases once the six-case or time limit is reached. Keep a runtime change only if the matched group still passes and saves at least 10 percent and two seconds. Record a gap when a comparable pair cannot fit. These measurements are performance experiments. Routine change checks retain their existing run limits and do not need a separate baseline.
4. **Narrow guards where the owner is clear.** Start in the three experiment files. Name the owning promise and any other source needed by the case. Use read-only selection on an edit to the promised behavior and an unrelated edit the broad guard used to select. Check the selection of every separate dependency named for the guard. Keep the broader guard where the test's use of multiple owners requires it. Preserve all protected checks and their input, host and process boundaries.
5. **Close.** Record kept changes, measured savings, guard effects, unmeasured files and any named possible removals. List each test edit and what failure remains observable through the same public promise. If no small experiment meets the threshold, close with the inventory, reasons and remaining gaps. Any new test needs a separate full justification and the Maintainer's approval before it is written.

**Doctrine surface.** None. The changes are limited to existing tests and their guard declarations in the three named files. No graph behavior, shipped runtime, template or governing rule changes.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../../DOCUMENTATION_PLAN.md):
cross-cutting prescription → governing layer (`AGENTS.md`);
deliberation about what to build → deliberation layer (`dev/`);
description of the software as it is → descriptive layer (`docs/`). A
plan's *Scope* must name the doctrine-surface touched (or an explicit
"no doctrine surface").
<!-- cairn:end documentation-tier-home -->

## Timing inventory and first experiment — 2026-12-09

I listed 151 test files with `test_graph.py roster cert-files --host mac` on an archive of `4621b5b9` using Cairn Python 3.13.13. From the local format-12 macOS store, 103 files had a passing latest result and unchanged test source, so their phase times are usable for ranking. Of the 44 stale records, 43 named changed test source and one did not pass. Four files had no saved timing. The local inventory with each status, commit and phase time is in `/private/tmp/cairn-runtime-audit.2au9up/inventory.csv`. File-level phase totals do not establish a matched speed baseline for individual cases. The three named candidate files remain stale.

The first experiment uses two existing cases in `tests/test_test_graph_port.py`: `test_markdown_edits_use_declared_inputs_and_keep_structural_discovery` and `test_shipped_templates_select_declared_promises_and_actual_inputs`. Between them they start the same `select` command 11 times. Use its existing public `cli.main` entry for those selection calls with the fixture root and the same arguments, exit status and output assertions. Keep the real `run` subprocesses, status checks, Git operations and protected fixture intact. Compare the same two cases on isolated copies of `4621b5b9`, with the candidate changing only those `select` calls and a test helper. The experiment uses serial pytest on macOS with Cairn Python 3.13.13. Keep the original tests if wall time saves less than two seconds or 10 percent, or if the checks differ.

**Experiment result.** Both cases passed on each copy. `/usr/bin/time -p` measured 106.16 seconds for the subprocess version and 104.39 seconds for the in-process candidate. The saving was 1.77 seconds (1.7 percent). Pytest reported 105.94 and 104.20 seconds respectively. The Mac's one-minute load average at start was 5.55 and 12.38 respectively, so the load was also different. The candidate did not meet either saving threshold. I kept the existing tests and saved the outputs and draft in `/private/tmp/cairn-runtime-audit.2au9up/`. The two named cases used 211 seconds of the 12-minute limit.

## Scope check

The proposal's standard-tier Decision authorizes streamlining and useful guard narrowing. Removing tests is secondary and needs a proposal that lists each case. New tests require full justification and prior approval. Broader coverage is outside the audit's objective. There is no independent scientific check in the accepted audit scope.

## Shown working

Record the inventory denominator, named cases, elapsed and phase time as available, passing outcomes, protected inputs kept, and selection evidence for each guard changed. A case that loses its promised failure, protected boundary or necessary selection keeps its existing setup or guard. Any timing batch states the exact host, file count and reason. The plan does not refresh the whole graph.

<!-- cairn:slot acceptance-doc-tooling -->
Run the standing claim, link, snippet and neutrality gates for the plan and related prose. Record inherited failures separately.
<!-- cairn:end acceptance-doc-tooling -->

<!-- cairn:slot verification-commands -->
Use Cairn's canonical Python and the scoped timing and selection commands recorded per experiment. Run the committed `coverage BASE HEAD` handoff if the audit changes test source or guards.
<!-- cairn:end verification-commands -->

## Plan review

### Internal review -- GPT-6.2 -- 2026-12-09

**Verdict:** Resolve the timing-gap scope before implementation.

I read the accepted proposal, plan, testing and protected-surface rules, plan
template, and the two-worker case at `1e3ae5426`. I did not run tests, the
graph, or timing experiments. I did not inspect the saved timing store.

**Foundations**

1. **What already exists?** The saved timings rank candidates, and the graph
   can report selections. The plan reuses both without adding audit tooling.
2. **Is the arc complete?** The plan preserves the named process, host and
   refusal boundaries, but the timing-gap instruction below needs resolution.
3. **Is there a simpler set of changes, including fewer tests?** The plan can
   close without test changes if no experiment meets the saving threshold.
   It retains existing tests and requires approval and justification for new
   ones, as the Maintainer directed.

**Finding**

1. **Resolve the accepted timing-gap work.** The accepted proposal's Proposal
   step 1 says to fill meaningful timing gaps in batches under existing run
   rules. Its Response 2 also caps experiments at six named cases and 12
   minutes and requires outstanding timings to remain visible. This plan's
   Inventory step instead leaves every file outside those experiments unrun.
   That can leave a meaningful gap unfilled solely because it is outside the
   three experiment files. Specify how meaningful gaps will be filled within
   the accepted limits, or record the scope delta and obtain the Maintainer's
   explicit allowance for leaving them unfilled. Recording the gaps alone does
   not establish that the accepted gap-filling outcome was met.

## Implementation response to plan review — 2026-12-09

I accepted the timing-gap finding. Step 1 now defines which gaps affect an audit decision and explains how to fill them from comparable records or an appropriately scoped batch. The approved limit still applies to the paired experiments. A gap that needs a separate named-run approval stays visible until that run is authorized. The audit preserves every existing test and requires prior approval before adding one. It records possible removals for the follow-on proposal.

## Code review

### Internal review -- Codex -- 2026-12-09

**Verdict: Resolve the inventory decision before closeout.** The measured candidate did not meet the agreed threshold, and retaining the existing tests and guards preserves the protected scope. The remaining timing gaps have not yet been assessed against the plan's definition of a meaningful gap.

**Finding.** Step 1 requires a decision on whether a missing figure could change which known cost the audit tackles, or prevent a comparison of a proposed saving. The inventory lists 44 stale and four missing records; the closeout explains that they are not baselines for the chosen pair, but does not assess whether they could change the choice of cost. The missing rows include `tests/test_test_graph_coupling.py` and `tests/test_test_graph_project_trust.py` in the scratch inventory. Close this by recording the assessment against the actual audit choice, naming any meaningful gap and the applicable saved evidence or smallest timing batch, or the reason it cannot be obtained under the existing approval rules. The paired experiment limit does not itself resolve a separate meaningful inventory gap.

**Foundations**

1. **What already exists?** The saved graph timings rank candidates; the two existing selector cases and their public entry point supplied the experiment without new audit tooling.
2. **Is the arc complete?** No tracked tests or guards changed between `4621b5b9` and `eff45abba`. The whole-file selector guard covers multiple selector calls, and the module-addition guard covers protected link and collision refusals. The inventory decision above remains open.
3. **Is there a simpler set of changes, including fewer tests?** Keeping the tests is supported by the measured saving. The Maintainer's condition requires approval and full justification for new tests; none was added or proposed.

**Evidence and limits.** I read the accepted proposal, this plan, the candidate test and guard sources, scratch inventory, paired logs and disposable patch. The logs show two passes on each side and elapsed times of 106.16 and 104.39 seconds: 1.77 seconds, or 1.7 percent, below both thresholds. The recorded load averages differ, so the pair does not establish a stable speedup. I did not run tests, the graph or a new timing experiment. I did not independently reconstruct the saved store or inventory classifications.

## Implementation closeout

The timing inventory and the two-case experiment are recorded above. Both upgrade files already use the existing public installer entry in process for routine setup and upgrade calls. The recorded-release cases in `tests/test_upgrade.py` use a real Git repository to distinguish a committed template from changed upstream bytes. The module-addition file's whole-file upgrade guard covers several entry points and the protected link and collision refusals. I kept those boundaries. The graph-port file's whole-file selector guard covers `read_worktree`, `result_keys` and `select_tests` among other entry points. A guard for only one of them would miss promises still exercised by the same file. I kept all three files' test and guard declarations.

The 44 stale timings and four missing timings remain visible in the inventory. None is a comparable baseline for the named pair. Later approved graph batches can supply current timings without an audit-only refresh. I found no justified test addition or named removal for this audit. The only candidate code was in the disposable experiment and did not meet the saving threshold. I ran no full graph or suite for the audit.

**Closeout review response.** I assigned an audit disposition to each of the 48 gaps and recorded the source changes beside its saved time in `/private/tmp/cairn-runtime-audit.2au9up/gap-disposition.csv`. The three named stale files drove the experiment or setup inspection. Among the other 41 stale files, the highest saved phase time was 153.44 seconds for `tests/test_upgrade_removes_retired_files.py`, below the smallest named candidate's 248.00 seconds. Source changes make those timings provisional. I found no other evidence that these files would displace the pilot or support a different safe fixture change. The four missing files are `tests/test_remote_tool.py`, `tests/test_session_environment.py`, `tests/test_test_graph_coupling.py` and `tests/test_test_graph_project_trust.py`. Their recently changed paths are useful inputs to the next ordinary Mac graph check, which will fill their timing records. They do not establish a comparable baseline for this paired optimization. Keep all remaining gaps visible in the inventory and refresh them when those files run for ordinary work.

## Later Mac graph evidence — 2026-12-10

The ordinary Mac batches supplied all four missing file timings. I read the format-12 graph with Cairn Python 3.13.13 at `b3efa7cf3`. All four passes apply at that commit and each recorded zero skips.

| File | Saved test time (seconds) | Run commit |
|---|---:|---|
| `tests/test_remote_tool.py` | 0.32 | `8a50aba68` |
| `tests/test_session_environment.py` | 26.93 | `7e39a1dc3` |
| `tests/test_test_graph_coupling.py` | 24.92 | `552f624bf` |
| `tests/test_test_graph_project_trust.py` | 42.45 | `51a72df25` |

These file timings fill the four inventory gaps. The experiment's two-case comparison still rests on its original paired runs.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Recent attribution recovery was partial. 13635 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| closeout | gpt-6.2-sol | high | 4 | 338545.6 | none | unknown |
| code-review | gpt-6.2-sol | high | 8 | 690297.4 | none | unknown |
| 4 | gpt-6.2-sol | high | 12 | 893191 | none | unknown |
| 3 | gpt-6.2-sol | high | 11 | 858325.8 | none | unknown |
| 1 | gpt-6.2-sol | high | 17 | 613647 | none | unknown |
| review-response | gpt-6.2-sol | high | 12 | 318826.8 | none | unknown |
| plan-review | gpt-6.1-terra | medium | 14 | 49659.6 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-codex-test-runtime-and-guards.md&#58; plan | gpt-6.2-sol | high | 36 | 886067.2 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-codex-test-runtime-and-guards.md&#58; decision | gpt-6.2-sol | high | 6 | 117468 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-codex-test-runtime-and-guards.md&#58; proposal-response | gpt-6.2-sol | high | 21 | 2005838 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-codex-test-runtime-and-guards.md&#58; Proposal Review | gpt-6.2-sol | high | 9 | 136344 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-codex-test-runtime-and-guards.md&#58; proposal | gpt-6.2-sol | high | 22 | 1889574.6 | none | unknown |

Commits: 8 before the archive commit (changed the plan or name it).
