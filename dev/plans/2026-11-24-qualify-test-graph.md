# Plan: Qualify parallel graph runs and selection

**Source proposal**: dev/proposals/archive/2026-11-23-claude-faster-testing.md
**Status**: awaiting-code-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-24
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/conventions.md, dev/rules/testing.md, dev/rules/working-agreements.md, dev/rules/development-environment.md
**In brief**: Make two-worker test runs trustworthy and measure graph selection against recorded history.

## Build summary

Make optional parallel graph runs retain the serial safeguards, and compare one small selection on each supported host. Score one declared historical sample against independently recorded failures and timings, and route gaps to bounded checks.

## Source proposal

The accepted Step 2 proposal, parts A Qualification and B, calls for opt-in xdist, worker-safe collection, outcomes and origins or a plain refusal, one paired comparison per platform, and one historical replay with failure and timing targets. The archived graph port left this work open. Release cutover and the remaining promise inventory have separate board homes.

## Scope

Before native initialization in `tests/conftest.py`, refuse an effective xdist start on the controller, including distribution requested with `--dist` and `--tx`, and refuse any xdist worker when the exact release token is active or any strict native context variable is present. This check applies to the controller and worker only in those modes. Retain serial execution including `-n 0` and the broad-run guard. In ordinary graph runs use the existing runner and plug-in to verify per-worker collection, outcomes and origins. Use optional `pytest-xdist` in an isolated environment and document the command in `dev/rules/development-environment.md`.

**Reuse.** `dev/tools/test_graph_run.py` already accepts `-n`, folds plugin results and checks worker origins; `dev/tools/test_graph_plugin.py` collects worker IDs and origins. Searches for `xdist`, `replay`, collection and origin hooks found these and the conftest guards. Extend them rather than create another runner. `test_graph.py replay` reports edited-test recall, which is not failure recall; score the latter independently.

### Documentation / doctrine surface

Document optional workers and any unsupported modes where developers invoke the graph; no change to release doctrine or independent native evidence requirements.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Make parallel execution safe, including explicit unsupported-mode refusals, and run focused fixture controls | None | Runner, hooks, focused checks and usage guidance |
| C2 | Run the same representative serial/two-worker pair on Mac, Linux and Windows; record outputs | C1; access to each host | Cross-host parity evidence and fixes |
| C3 | Declare, execute and score the historical replay after the relevant promise inventory exists; route misses | C1 and enough source/guard inventory to interpret results | Replay evidence and bounded follow-up selections |

## Acceptance criteria

**C1.** One small fixture uses real collection, setup skip, failure and teardown through the graph runner and plug-in. Require complete, consistent collection and usable in-checkout origins from every worker before crediting results. Reuse xdist's collection comparison where it provides this guarantee. Reject missing or inconsistent reports and foreign origins. Release and strict native modes refuse an effective parallel start before tests or report writes. A broad parallel selection refuses before a test body runs and earns no result. Use one negative control per refusal class where committed evidence does not establish it.

**C2.** Run `tests/unit/test_merge_module.py`, `tests/test_test_graph_port.py`, and `tests/contract/test_board_closeout_warning.py` once serially and once with two workers on each host. Use two fresh disposable checkouts of one committed candidate per host, a shared isolated dependency environment and `run --files` (add `-n 2` on the worker run). Capture the actual plug-in result passed to `fold_results` with an ignored observer that delegates unchanged. Compare collected IDs, final outcomes and origin checks; read any skip reasons from the tests. Record candidate, Python, host, commands, exit status, elapsed and divergence. Fix worker-only failures and retry the affected check only. A missing host or unresolved divergence keeps C2 open.

**C3.** Freeze the six failures across five paths from `dev/measurement/certification-run-2026-11-12-per-file.csv` before selection. Replay `072d82d2` against its parent once in a disposable historical checkout with the current tool. Configure the old `tests` and `_scaffold` directories under `bootstrap`, and the old top-level `tools`. Verify those roots and show that the declared failure paths and changed code enter the replay. Map historical paths via Git rename and layout history and record unmapped paths. Score selected known failures divided by six and estimate share as selected case-time sums divided by the full CSV's case-time sum. Compare with the 85% and 20% targets and describe limits at file level. Link route misses or weak areas to actual bounded current graph-runner outcomes. Missing or unavailable evidence leaves C3 open.

## Scope delta

**Scope delta**: preserved across Step 2. Release integration and the remaining inventory stay in their existing board homes; qualification depends on sufficient inventory, not a substitute for it.

## Verification

The public promises are `run -n` and the existing serial and release/native checks. Use the C1 fixture and negative controls, the single C2 paired set on each host, and C3's one replay and targeted checks. Record actual commands, evidence and elapsed time; no broad run, artificial timing or full certification. Run applicable prose gates and `python dev/tools/claim_check.py` for changed documents before commit. Code review and Security Review inspect worker trust boundaries and unsupported modes; close only when required host evidence and replay disposition exist.

## Plan review -- GPT-6.2 Sol (Security Review) -- 2026-11-24

```
Reviewed commit: 17f78c7de70116165b57b3047bac35ef2bc0e13c
```

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

The plan qualifies optional workers against serial results and keeps strict native evidence on its established serial route.

1. **Should this happen as framed?** Yes, after closing the launch and collection boundaries below. Step 2 A and B require complete collection, outcomes and origins or refusal.
2. **Best alternative.** Use xdist's existing collection comparison wherever it guarantees agreement and keep the graph's own evidence checks. The installed xdist load scheduler compares initial worker collections before scheduling.
3. **What would show it wrong?** Distributed native initialization or pass credit backed by missing or inconsistent worker collection. The graph plug-in unions IDs and records worker origins separately at `dev/tools/test_graph_plugin.py` lines 67–87.

**Does any rule weaken or disappear?** Retain the existing serial release, native and broad-run rules. Qualify those boundaries before enabling parallel graph use.

**Blocking 1.** The installed xdist checks `dist` and `tx` independently of `numprocesses`, and clears `numprocesses` in workers. Replace the first Scope sentence with these words.

> When the exact release token is active or any strict native context variable is present, refuse an effective xdist launch on the controller and refuse an xdist worker before native initialization. Cover distribution via `--dist` and `--tx` as well as `-n`. With no workers, including `-n 0`, keep the serial route.

**Blocking 2.** In C1, replace the second sentence with these words.

> Compare serial and parallel node membership and final outcomes. Require complete, consistent collection and usable checkout origins from each worker before crediting results. Reuse xdist's collection comparison where it establishes agreement. Reject missing or inconsistent worker collection and missing or foreign worker origins.

In C1, replace “the broad-run guard still applies with workers” with “a broad parallel selection refuses before any test body runs and credits no graph result”.

**Coverage and gaps.** Read the proposal, conftest, graph plug-in and runner, and installed xdist controller, worker and load-scheduler source. No tests, host comparisons or replay. The extra words give exact plan edits for two boundary failures.

## Ordinary plan review — GPT-6.1 Terra (Medium), 2026-11-24

**Reviewed commit**: `17f78c7d`. **Distance**: independent reviewer, not the author. **Result**: REVISE. Elapsed and token use: unknown.

1. **Should this happen as framed?** Yes, after the blocking corrections below: a bounded paired comparison on each host and historical replay follow accepted proposal A and B, but historical layout and follow-up recording need an executable route.
2. **Best alternative.** Adapt the existing replay for the historical layout and reuse independently recorded failure and case-time evidence; a second runner or a new broad certification would add cost without establishing the required comparison. The plan correctly separates older wall time from the case-time estimate.
3. **What would show it wrong?** A parallel run with missing worker results, differing membership or origins, or a replay silently omitting historical source or test paths would undermine qualification. `dev/tools/test_graph.py` builds replay source roots from the current configuration; `git ls-tree 072d82d2` shows historical `bootstrap` and `tools` roots.

**Blocking — historical layout.** Add to C3: “Map the historical bootstrap/tests, bootstrap/_scaffold and tools roots to their current counterparts, using Git layout history and a temporary adapted replay configuration or equivalent explicit mapping. Before scoring, demonstrate that representative changed historical source paths and known-failure test paths enter the replay, and record selected paths with their mapped counterparts.” Otherwise the current-root replay can omit the historical sample and yield misleading recall or timing.

**Blocking — recorded follow-ups.** Replace “Route each miss or weak area to bounded current guards, preserving traceable outcomes if runnable.” with: “Run bounded current guards for each miss or weak area through the graph runner and record their traceable outcomes in this workflow; if a required check cannot run, record the blocker and keep C3 open.” Accepted qualification requires targeted checks and graph-runner results in the same workflow.

**Coverage and limits.** Read the plan at the named commit, accepted proposal A and B and verification, the replay source, and the historical top-level tree. Did not run tests, host pairs or replay, inspect the full historical tree or host environments, or cover Security Review.

## Plan review response -- Codex -- 2026-11-24

Applied the exact findings in `7f429e59`. Effective distributed starts refuse before protected execution. Ordinary results require consistent worker collection and origins. The historical replay uses verified old roots and leaves disposition open until each required targeted result exists. Elapsed and tokens unknown.

## Worker verification -- Codex -- 2026-11-24

C1 landed in `4dac8d6d`. The worker result and strict-start fixture passed with optional xdist under Python 3.12.9. The broad parallel refusal passed with Python 3.13.13 and left the body marker absent. The first C2 attempt reached the graph’s origin guard in all three hosts because nested fixtures inherited their outer checkout. `ea86514b` isolates the nested fixtures and retains the guard.

C2 compared serial with two workers via `run --files` on the three named files, from clean copies of `ea86514b6343bff9f55a4abc6bf0df1a45fbba0a`. The same 19 node identities, final outcomes and accepted origin reports matched per host.

| Host | Python | Passed | Skipped | Serial | Two workers |
|---|---|---|---|---|---|
| macOS | 3.13.13 | 19 | 0 | 9.39 s | 8.88 s |
| Linux | 3.13.13 | 19 | 0 | 10.96 s | 3.92 s |
| Windows | 3.13.18 | 18 | 1 | 50.79 s | 40.80 s |

Windows skipped `test_warning_escapes_untrusted_name_and_never_shows_closeout` in both runs because Windows forbids control characters in filenames. These are timings of the paired selection only. No whole suite or certification. Other elapsed and tokens unknown.

## Historical replay -- Codex -- 2026-11-24

The configured historical roots included all five failure files from the independently recorded CSV. One replay of `072d82d2` against its parent found one change, to the promise-unit-testing plan. No test selected. That is 0 of the 6 recorded failures and 0 of 2,937.3 recorded case-seconds. The commit changed a plan rather than the source behind those failures, so the sample cannot establish the 85% detection or 20% timing targets for a functional change.

The five historic paths map to the same relative file names under the current `tests/` root. The graph ran just those files and the required canary at `dd06224f1b931e33e72806d0b48f09c2cac71b30` on macOS with Python 3.13.13. File results were pass for Git reads, board JSON and fork advisory. The portable-sweep fixture could not bind loopback inside the sandbox. Its single focused retry passed 152 cases with 2 skips. The AST file reports six fingerprint changes from the documented installer docstrings in `eec70873`. Executable AST comparisons matched, and this candidate’s expected pin update belongs to Step 2 signing. No whole suite ran.

**Benefit versus cost**: worth it for two-worker capability and clear refusal behavior. The replay has no usable functional-change estimate. Worker timings are limited to the paired selection. Revisit selection savings when an identified functional regression and its original run can be compared. Elapsed and tokens unknown outside the recorded runs.
