# Plan: Recover plan costs from linked worktrees

**Source proposal**: dev/proposals/archive/2026-12-12-codex-linked-worktree-archive-costs.md
**Status**: ready-to-implement
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-12
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md), [Custom session routines](../rules/custom_session_routines.md)

## Build summary

Use the verified main checkout's Meter costs when archiving from an unregistered linked worktree, and close the archive stage after unrelated commits.

## What exists

- The archiver's `_stage_logs` locates its own stage log and a distinct shared log only when the work-intent tool belongs to that checkout. The intent engine's `shared_intents_path` checks both directions of the Git worktree pointer chain and rejects linked path components. Reuse the verified shared-log result to identify the main checkout. [Archiver](../tools/archive.py) · [Worktree proof](../tools/_intent/shared.py)
- The session environment's `folder_refusal` checks the prefix, rejects relative paths and resolves the target. Git's index locator requires a named index in the known administration directory. Meter's workdir parser requires an absolute Windows path with backslashes. Git worktree pointers can be relative and can use forward slashes with drive letters. Put the prefix check in the intent engine's existing pointer decoder, where it applies to every decoded pointer. [Environment path validation](../tools/_session/environment.py) · [Git reader](../tools/git_read.py) · [Meter config](../tools/_meter/config.py)
- Meter's `plan_costs` matches a configured checkout by its exact path. It returns “checkout is not configured for Meter” before any provider refresh if there is no match. Its saved route uses the existing ledger. A normal explicit refresh uses the approved sources and projects and returns only the current configured project's aggregate. The archiver already matches exact plan and proposal rows and keeps earlier measured rows and independent timing. [Meter](../tools/_meter/scan.py)
- The intent CLI's `_archive_commit` proves an archive move at `HEAD` and also serves the post-commit hook. The existing Git reader supports bounded history and tree queries. A read at `ac6715558` found the direct-use archive `e2301d3d9` with a first-parent query on the two exact paths. [Intent CLI](../tools/_intent/cli.py) · [Git reader](../tools/git_read.py)

**Planned symbols.** No new public symbols.

| Symbol | Job |
|---|---|
| `archive._plan_costs` | Extend the existing private request to select the verified fallback only on the unconfigured-checkout result. |
| `_intent.shared._absolute_pointer` | Extend the existing private decoder to refuse Windows network and device prefixes before inspecting the decoded target. |
| `_intent.cli._archive_move` | Extract the existing private move proof so both stage close and the hook can verify an exact commit. |
| `_intent.cli._latest_archive_touch` | Find the most recent first-parent commit that touched either exact path at the captured tip. |

## The work

1. **Select the Meter report.** In `dev/tools/archive.py`, ask Meter for the local checkout first. A local report or any failure other than the specific unconfigured-checkout result follows the existing route. For that result, take only the verified main root identified by the distinct shared intent-log path. In `dev/tools/_intent/shared.py`, check the decoded contents of the checkout's `.git` pointer, the worktree's `commondir` and its `gitdir` back-pointer in their existing decoder. On Windows, normalize slash direction in text and refuse a network-share or device namespace prefix before any resolve, existence test, open or link check on the named target. This covers two leading separators, including mixed separators, and the native device namespace prefix. Keep ordinary relative and drive-letter paths and both reciprocal and link checks. If verification fails, keep the ordinary no-cost warning. Pass the verified main root to the existing exact Meter lookup, and keep the selected root for the batch's saved retry. A saved request uses the ledger with no collection. After the existing batch preflight, explicit `--refresh-meter` may run the ordinary consented refresh once. Keep the existing recheck before moving files, exact report row matching, unknowns, coverage labels, and independent timing.
2. **Verify the archive before closing.** In `dev/tools/_intent/cli.py`, keep the exact active lifecycle path and derive its matching archive path as today. Capture the current commit. Use the bounded Git reader and a path-limited first-parent query with rename detection off to identify the latest touch of either path in that commit's history. Verify a single-parent candidate with the existing regular-file source deletion, destination addition, same title and allowed lifecycle status. Verify that the source is absent and the proved regular archive blob is still at the captured tip. Missing, failed or ambiguous evidence leaves the stage active. A merge that introduces the archive or a later touch of either path also leaves it active. Keep the existing receipt, run, latest-stage and timestamp checks and write the same marker on success. At the final comparison just before append, refuse if `HEAD` differs from the captured tip. Keep comparison and append separate. For the post-commit hook, retain the exact move check at `HEAD` with no history lookup.
3. **Ship and explain.** Apply these changes to the byte-identical copies at `templates/modules/default-on/archive.py`, `templates/modules/team-gated/_intent/cli.py` and `templates/modules/team-gated/_intent/shared.py`. Refresh the matching rows in `dev/.cairn/cairn-lock.yml` through the existing finalize route. Explain the already-attributed fallback, existing refresh scope and linked session guidance in [Measurement](../measurement/README.md). Update the affected tool promises and the existing Unreleased changelog at closeout. No governing doctrine change.

## Scope check

Matches the [accepted heavy proposal](../proposals/archive/2026-12-12-codex-linked-worktree-archive-costs.md) and its review response, accepted at `bdf3ee2c9`. The direct-use and Promise graph tables have already been recovered at `e2301d3d9` and `e0bd61064`. The work uses the existing Meter attribution, configuration, consent and Git reader boundaries. The plan receives one ordinary and one Security Review before implementation.

## Shown working

- On the committed implementation, run `python -B dev/tools/test_graph.py run --files tests/test_archive.py tests/test_intents.py` with Cairn Python. These files cover archive moves and exact cost rows, unconfigured warnings, captured stage closure and refusals, and release of held claims at the archive commit. At handoff run the existing read-only graph coverage comparison for the committed change.
- In disposable Git worktrees with synthetic Meter data, register both checkouts and give only the main report an exact row for the plan. Verify that the local report remains selected, main is never queried, and costs stay unknown. Then register only the verified main checkout and include both the exact requested plan row and an unrelated row in its report. Check the table, no collection in saved mode, and one ordinary explicit refresh with the saved retry still aimed at the chosen project if refresh fails. Break the reciprocal worktree pointer proof and verify that the archiver warns and never asks for another checkout's report.
- In the disposable fallback probe, keep valid Git metadata for archive preflight and supply a fake Windows network-share spelling when the reused proof reads a pointer. Exercise the Windows prefix check offline. Use a filesystem spy that fails if the proof inspects that target. Verify the archive warns and makes no fallback Meter request. Record the command and observed refusal.
- In a disposable repository, call `stage --close-archive` with the captured receipt after a valid single-parent archive followed by an unrelated commit. Verify exactly one marker for that run. Verify that later changes to either path, an archive introduced in a merge, or a changed tip at the final comparison leave the stage log untouched. Use the existing intent cases for a stale or wrong-run receipt, invalid move and hook behavior. Record the commands and outcomes of the planted refusals. Keep disposable probes out of the repo. Any new permanent test needs separate justification and Maintainer approval.
- Compare both shipped copies with their self-hosted twins, verify installer integrity for the updated lock rows, and run the standing prose gates on changed prose. Record the interpreter, commands and results in the closeout. No independent scientific check applies.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Codex (Terra, independent Reviewer) -- 2026-12-12

**Finding — Registered checkout precedence.** The accepted proposal says a registered local checkout keeps its own report even when it has no matching plan rows. The plan's synthetic checks exercise a registered checkout and an exact match, but do not require a registered local report without a match while the verified main report has one. An implementation that falls back on a missing row instead of the unconfigured-checkout result could then put another report's costs in the table. Add that case to the disposable archive probe: register both checkouts, give only the main report an exact plan row, and verify the local report remains selected and the missing costs stay unknown.

I reviewed plan `69e47feff`, the accepted proposal and its review response, `_stage_logs`, the reciprocal worktree proof, Meter's `plan_costs`, and the existing close and hook paths. Meter checks the configured checkout before refresh; the existing stage-log lookup only returns a distinct shared log when its intent tool belongs to the checkout. I searched for existing archive and shared-intent helpers and first-parent queries; `_archive_commit` and `shared_intents_path` were known positives. A disposable Git probe confirmed that a path-limited first-parent query skips an unrelated merge and returns the earlier archive commit. I did not run archive, stage close, or provider collection. The proposed end-to-end probes still need to establish those behaviors.

**Foundations:**

1. **What already exists?** The verified shared-log lookup, exact Meter project lookup, archive move proof and bounded Git reader provide the pieces; the plan reuses them.
2. **Is the arc complete?** The accepted scope, shipped copies, lock rows, close behavior and failure probes are covered, subject to the precedence gap above.
3. **Is there a simpler set of changes, including fewer tests?** Extend the listed disposable synthetic probe rather than add a permanent test; keep existing archive and intent cases.

## Security Review -- Codex (Sol, plan-stage Security Reviewer, high tier) -- 2026-12-12

**Finding — Refuse Windows network paths before checking Git pointers.** Step 1 calls the shared-log proof in a new place. The current archiver reaches it for timing only when Meter has matching rows (`dev/tools/archive.py:474`). The proof checks decoded Git pointer targets for links before it finishes verifying their relationship to the checkout (`dev/tools/_intent/shared.py:119`). The link check uses `lstat`, which touches the filesystem (`dev/tools/_session/contained.py:115`). A pointer that names a Windows network share can contact that share before the proof refuses the checkout. The file and path rule in `dev/modules/security-review.md` requires refusal before such access.

**Satisfier.** Require the reused proof to reject network and device paths before filesystem access to any decoded pointer target. Preserve both the reciprocal comparisons and the checks for links. Add one offline case to the disposable fallback probe. Plant a Windows network-share spelling and use a filesystem spy that fails if the proof touches that path. Check that the archive warns and makes no fallback Meter request. This guard belongs to the proof the plan newly trusts. The plan currently names only its callers among the files to change.

I reviewed `69e47feff` against the accepted proposal, the shared-log proof, Meter's exact checkout selection and the existing archive-close and hook checks. A Python 3.13.13 `PureWindowsPath` probe confirmed that rebuilding a component from a network-share anchor retains that anchor. It opened no filesystem paths. I did not run Windows, the archive or close commands, or provider collection. The implementation probes still need to establish the behavior of the new paths.

## Response -- Codex (plan author) -- 2026-12-12

- **Registered checkout precedence.** Accept. The disposable probe now registers both checkouts and gives only the main report a matching row. It must show that the archiver keeps the local report, asks Meter for no main report, and leaves costs unknown.
- **Windows pointer refusal.** Accept. A writer who can alter a Git pointer can supply a network target. A filesystem check could contact that host before the current reciprocal proof rejects it. The existing decoder now owns the planned lexical refusal for all three pointer texts, including in the shipped twin. The broader validators have different path contracts. Add the offline filesystem-spy case to the existing probe and keep existing protections and test files.
