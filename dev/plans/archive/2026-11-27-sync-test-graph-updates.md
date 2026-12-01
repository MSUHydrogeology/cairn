# Plan: Bring the latest test graph controls into Cairn

**Source proposal**: dev/proposals/archive/2026-11-27-codex-sync-test-graph-updates.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-27
**Rules that apply**: dev/rules/testing.md, dev/rules/certifying-runs.md, dev/rules/protected-surfaces.md

## Build summary

Add preview, resume, and promise coverage to Cairn's test graph. Verify named launches and workers more precisely while respecting the saved evidence and the existing release path.

## Source proposal

The [accepted proposal](../../proposals/archive/2026-11-27-codex-sync-test-graph-updates.md) brings over the missing modflow_tools behavior for Cairn's development checkout. Complete it before the accepted Meter work.

## Scope

Use the committed modflow_tools graph at `74606320` as the source, including the earlier coverage, environment and receipt changes cited in the proposal. Edit the local selector, runner, plug-in, configuration, tests, `dev/rules/testing.md` and testing guide. Preserve release roster, native candidate validation, the shared certifier and exact receipts. Keep the existing format-9 store and format-8 reader. Keep the current promise-only rule and template handling. Adopter shipment remains separate.

**Reuse.** Compare source functions with `dev/tools/test_graph.py`, `dev/tools/test_graph_run.py`, and `dev/tools/test_graph_plugin.py` before porting. Keep inspection in `dev/tools/test_graph_coverage.py` and installed-package measurement in `dev/tools/test_graph_environment.py`. Extend the ordinary workflow with upstream preparation, pending recipe and publication checks. Preserve Cairn's native driver and branch at the existing command entry. Reuse safe path, board read, selection, graph applicability and writer lock helpers. Watch only installed packages exercised by Cairn's own tests.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Port coverage and lookup, confirm selector behavior, and update handoff guidance | Bounded read-only checks | Cairn graph and local guide |
| C2 | Port ordinary preparation, resume, exact pytest launch, environment admission and locked publication | One implementation round and focused cross-platform verification | Cairn runner, plug-in and CLI |

## Acceptance criteria

- C1. Committed and current coverage and owner lookup read only. Distinguish explicit guards from candidates, report incomplete or ambiguous comparisons, and identify named setup checks at handoff. Changes to test evidence inputs and explicit promises select affected tests. Unchanged implementation or readable template wording alone preserves passes. An unreadable or malformed declaration cannot clear a failure, including on recovery.
- C1. At implementation handoff, the implementing agent runs coverage on the implementation range, resolves incomplete comparisons, and records named checks and why they apply for uncertain shared setup. Put the instruction in the testing rule.
- C2. Preview and execution use the same ordinary preparation. Preview creates no store and launches nothing. Require invocation-specific approval for whole-graph ordinary launches, including conditional fallback and resume. Named resume requires the original canonical set and a valid saved binding to current applicable inputs. Earlier compatible boards and ordinary recipes remain readable.
- C2. Keep new ordinary recipes in a bounded per-platform file in the existing store. Read and replace it under the existing writer lock for publication. Recheck its bound board sequence, environment, inputs and surviving result triggers, and treat absent or interrupted recipe publication as no valid resume. Include optional watched-package identity in the existing ordinary digest shape and keep the native fingerprint. Existing Cairn format-9 readers must still accept the board.
- C2. Named launches check the complete applicable canary and exact tracked files, Python arguments and local workers before setup runs. Suppress out-of-scope launches on every path. A reported environment that disagrees with the controller or worker measurement cannot publish trusted evidence. Admission checks are driven by Cairn's watched packages and retain eligible earlier passes.
- C2. The locked ordinary merge preserves newer applicable failures, unrelated verdicts and existing release evidence. An ordinary pass creates no release receipt or base. A newer ordinary failure still shows a release gap until eligible evidence resolves it. The native adapter keeps its existing candidate, exact-case, collection, environment and host checks.
- C2. Capture sequence cutoffs before every ordinary batch. Under the common writer lock, compare fresh applicable results and withhold a pass and its miss if a newer failure would be lost. Guard this for named and unnamed runs and through pruning. Shared preview and execution refuse an unsupported newer board version before launch. Keep the locked refusal before writing.

## Scope delta

**Scope delta**: preserved.

## Verification

Update the source-owned promises for the selector, runner and guide. Run focused public CLI controls in `tests/test_test_graph_port.py` for the changed promises, including preview, approval, resume, exact collection, workers, environment, writer conflict and a retained release receipt. Reuse the relevant existing certification fixtures for the release boundary. Use one small named check per supported host and one read-only live preview. Use focused positive fixtures for promise change, unchanged wording, malformed template recovery and unclear setup lookup. Record checks in the plan. Run scoped prose gates. No whole-suite run.

Check the handoff rule against a shared setup edit. Check an unnamed launch that overlaps a newer failure, newer board refusal for preview and execution, and whether the prior format-9 reader still accepts the board after an ordinary run that has a saved recipe.

## Plan review -- GPT-6.1 Terra (Reviewer) -- 2026-11-27

```
Reviewed commit: ac3f5dada515e0e908aac11e94697e7103e18241
```

**Obligation**: Internal
**Tier**: Internal
**Verdict**: REVISE
**Findings**: raised
**Elapsed**: unknown
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** The two chunks preserve the native release boundary while bringing the accepted ordinary controls into the existing tools, but the handoff duty needs the correction below. [Scope](#scope)
2. **Best alternative.** Extend the existing graph and reuse its public checks; replacing the runner would put the release adapter at risk. [Scope](#scope), [Verification](#verification)
3. **What would show it wrong?** A handoff that leaves an incomplete comparison unresolved, or fails to record justified checks for unclear shared setup edits, would miss the accepted verification duty. [Source proposal](../proposals/archive/2026-11-27-codex-sync-test-graph-updates.md)

**Blocking.** Add `dev/rules/testing.md` to Scope as the authoritative rule to update. In C1 acceptance and Verification, specify that the implementer reads coverage for the implementation range at handoff, resolves incomplete comparisons, and records justified named checks for unclear shared setup edits. The accepted proposal requires these steps; the current plan only says to identify checks. The added rule and checks close this finding.

I read the committed plan, accepted proposal, current plan template and testing rule. The plan does not propose removing an existing rule; the finding protects the new duty's authoritative home. The proposed focused public checks fit the permanent-test budget if existing checks are reused. I ran no tests and did not verify host behavior or the upstream implementation; Security Review is separate.


## Plan review -- GPT-6.2 Sol (Security Review) -- 2026-11-27

```
Reviewed commit: ac3f5dada515e0e908aac11e94697e7103e18241
```

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Verdict**: REVISE
**Findings**: raised
**Elapsed**: unknown
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Adopt the ordinary-run controls once the plan specifies how the ordinary writer preserves newer failures. The existing native adapter independently verifies candidate inputs, exact collection and receipt eligibility. [Acceptance criteria](#acceptance-criteria)
2. **Best alternative.** Keep the native entry and merge in place, and use shared read-only preparation for ordinary preview and launch. Apply the source's named-run protection to unnamed ordinary launches too. The source at `74606320` checks launch sequence cutoffs and protects saved verdicts only on the named route.
3. **What would show it wrong?** A refused preview that launches or writes, a resume that inherits whole-graph approval, an ordinary pass that supersedes a newer applicable failure, or an ordinary result that establishes a release receipt would break the plan's trust boundaries. [Accepted proposal](../proposals/archive/2026-11-27-codex-sync-test-graph-updates.md)

**Blocking.** Add to C2 acceptance: “Before every ordinary launch batch, capture per-file sequence cutoffs from a current board read. Under the common writer lock, compare the fresh board against the invocation’s current inputs and discard any passing result and associated miss that would replace a newer applicable failure. Preserve unrelated verdicts when moving historical outcomes or pruning snapshots. Refuse an unsupported newer store format in shared preview and execution preparation before any launch, and retain the locked refusal at write time.” The source preparation treats an unsupported board as empty. Cairn currently refuses it before launch. Add to Verification: “Exercise a newer applicable failure arriving during an unnamed ordinary launch, and exercise both preview and execution against a newer store format with no launch or store changes.”

I read the committed plan and proposal, Cairn’s runner, certifier and release gap checks, the source runner’s preparation, admission and publication, and the protected-surface and certifying-run rules. I ran no tests and did not verify host behavior or review future implementation.

## Response -- Codex (plan author) -- 2026-11-27

The plan now names the authoritative testing rule and the handoff trigger.
It requires failure protection for every ordinary batch and early format
refusal. A separately bound ordinary recipe keeps the format-9 board
readable by Cairn's earlier reader. The additional checks exercise the
three failure boundaries directly.

**Disposition**: ready-to-implement
**Elapsed**: unknown
**Tokens**: unknown

## Implementation closeout -- Codex -- 2026-11-27

C1 at f1ebe521 brings in promise coverage and owner lookup, with tests for
explicit guards, plain imports, readable template edits and unreadable input.
C2 at c3561dca adds preview, saved resume, exact launches and local worker
reports. The ordinary continuation sits beside the format-9 board.

Focused macOS cases passed for the launch guard, two local workers, missing
and mismatched worker reports, exact resume, a newer ordinary failure and
existing release evidence. The live preview read the board and named its
required environment check. The Linux and Windows checks are in parallel
with the reviews. No whole suite or certification ran.

**Elapsed**: unknown
**Tokens**: unknown

## Code review -- GPT-6.1 Terra (Reviewer) -- 2026-11-27

```
Reviewed commit: ec80af67a0bd001d140f9b28ce5bcf8b2d1db81c
```

**Obligation**: Internal
**Tier**: Internal
**Verdict**: ACCEPT
**Findings**: none
**Elapsed**: unknown
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** The change makes coverage and ordinary runs inspectable while retaining the release boundary. I checked the shared preparation and the separately bound recipe in `dev/tools/test_graph_run.py`.
2. **Best alternative.** Extending the existing runner and selector keeps the native release adapter and format-9 board; the new coverage and environment modules keep their distinct duties. I searched `dev/tools` for competing implementations of their entry points and found none.
3. **What would show it wrong?** A preview that launches or writes, a resume accepted after its inputs change, or a passing ordinary result that replaces a newer applicable failure would break the accepted plan. The public checks in `tests/test_test_graph_port.py` exercise these boundaries.

I read the committed plan, selector, coverage report, ordinary preparation and publication, plug-in, environment measurement, guide changes and focused checks. The implementer reported that the range coverage check had no incomplete comparisons or shared setup edits; its record remains to be added. I ran no tests and did not independently verify host behavior or every selector branch. Security Review is separate.

## Code review -- GPT-6.2 Sol (Security Review) -- 2026-11-27

**Reviewed commit**: `ec80af67a0bd001d140f9b28ce5bcf8b2d1db81c` (range `c0cb1c19..ec80af67`)
**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Verdict**: REVISE
**Findings**: raised
**Elapsed**: unknown
**Tokens**: unknown

**Should this happen as framed?** Adopt the launch and publication controls after enforcing worker topology before pytest setup and making interrupted recipe replacement fail closed. The ordinary writer checks current inputs and sequence cutoffs under the common lock, and compares release receipts and bases before publication.

**Best alternative.** Keep the shared ordinary preparation and native release adapter. Reuse the worker validation at both pytest entry hooks, and clear a superseded recipe under the existing lock before publishing its replacement board.

**What would show it wrong?** Setup loading with an invalid bound worker mode, an interrupted publication that leaves a consumed recipe resumable, or an ordinary result changing a release receipt or base would break the accepted boundaries.

**Blocking.** `dev/tools/test_graph_plugin.py` lines 87–116 check worker topology in `pytest_cmdline_main`, which follows the initial setup hook. Extract the worker check and call it from `pytest_load_initial_conftests` on the early parsed arguments before yielding. Keep the final check on the parsed configuration.

**Blocking.** `dev/tools/test_graph_run.py` lines 2327–2334 and 2868–2902 permit an older recipe sequence and update or remove the recipe after replacing the board. If publication stops before the recipe update, a superseded recipe with surviving triggers can still be accepted. When `update_recipe` is true, clear the obsolete recipe under the writer lock before board replacement and stop publication if clearing fails. Publish any successor after board replacement. Preserve compatible recipes across unrelated writes.

**Rule alignment.** `dev/rules/certifying-runs.md` says function body edits select their guards. Replace that sentence with “A function body edit leaves saved results intact when its declared promise and tracked test inputs are unchanged.” This brings the release procedure into line with C1 and the Maintainer’s promise-only rule.

I read the committed plan and changed launch, environment, resume and publication paths, including the native release entry and receipt preservation check. I ran no tests and did not verify host behavior or the complete selector.

## Response -- Codex (implementation) -- 2026-11-27

Worker settings are now checked before pytest imports setup and again before
workers launch. The writer clears an invalidated continuation before
replacing the board. Three focused macOS checks passed, including two real
workers, refusal before setup and the order of recipe removal. The release
rule now describes promise-only invalidation.

Windows passed the named-run and pass-reuse check at c3561dca. Linux passed
it at ec80af67 after the watcher learned that interpreter's system package
scheme. The read-only coverage handoff for c0cb1c19..c3561dca had no
incomplete comparisons or shared setup changes. Its two new prose guard
advisories are covered by the behavior checks and prose review.

Dispositions: accept for both code findings and the guidance correction.
No issue was assigned. No full certification or release operation ran.

**Benefit versus cost**: Read-only preparation and resumable focused runs
help avoid repeated work. The watched package check and resume file fit
within the existing runner and store. Runtime impact was not measured.

**Disposition**: ready-to-archive
**Elapsed**: unknown
**Tokens**: unknown

## Plan costs

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| C2 | gpt-6.2-sol | high | 77 | 6369418 | unknown |
| C1 | gpt-6.2-sol | high | 21 | 1220983.2 | unknown |

Commits: 11 before the archive commit (changed the plan or name it).
