# Plan: Windows receipt test

**Source proposal**: [Finish the remaining Windows test graph checks](../../proposals/archive/2026-12-10-codex-finish-windows-graph-checks.md), Decision 2
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-10
**Rules that apply**: [testing](../../rules/testing.md), [protected surfaces](../../rules/protected-surfaces.md), [certifying runs](../../rules/certifying-runs.md)

## Build summary

Make the existing release receipt test finish within a usable Windows run while retaining its verification and assertions.

## What exists

`test_documented_release_verdict_keeps_only_complete_named_receipts` in `tests/test_test_graph_port.py` builds a committed scratch checkout and uses external graph commands to exercise candidate verification, collection and receipt storage. Its fixture wraps the real `open_candidate` after verification and narrows the candidate roster. The later race injection runs in process with substituted `open_candidate` and `lock_report` for that specific race; it does not establish the same verification as the external commands. The existing `test_a_green_survives_more_runs_than_the_old_snapshot_cap` separately exercises retention beyond the old snapshot cap.

## The work

Change only the existing receipt test in `tests/test_test_graph_port.py`. No doctrine surface, graph implementation, production time limit or receipt policy changes. Keep the two real subprocesses for concurrent acquisition and the direct named pytest failure.

Replace the nine unrelated commits and their repeated checks with one unrelated commit. Still assert the command runs zero test files and the original receipt's origin and sequence carry forward. The separate retention case remains unchanged; this receipt test no longer proves nine-commit retention.

Time the existing acquisition and later phases on Windows, and use a bounded acquisition wait appropriate to the measured host. If the one-commit change and wait do not finish the whole case within the 25-minute outer bound, reduce repeated startup only where the same committed scratch checkout and real candidate and module-origin verification still execute. Keep validation-sensitive commands external unless an alternative demonstrably imports the scratch checkout's graph and executes its real `open_candidate` and `lock_report`; the race injection's substitutes are not evidence of that. Retain at least one external `test_graph.py` invocation, exit-code and output checks, real stored receipts, and the newer matching failure's certification gap. Preserve every other existing assertion or its equivalent; account for each assertion against the edited test before running it. If the full case still exceeds 25 minutes, record the measured bottleneck and stop for the Maintainer's direction.

## Scope check

Decision 2 is accepted at standard tier for the existing receipt test and one unrelated commit. Decision 1 has its own [runner fixtures plan](2026-12-10-windows-runner-fixtures.md), which owns the joint proposal's costs. Neither plan authorizes implementation in this planning and review assignment.

## Shown working

After the test edit is committed, run the existing named receipt case on native Windows with the project's `cairn` Python and a 25-minute outer bound. Record interpreter, command, acquisition timing, total elapsed time, exit status and result. Inspect the assertion account and confirm the two external acquisitions admit one attempt, the single unrelated commit carries the receipt without rerunning the file, and a newer failure leaves a certification gap. Verify that the direct named pytest failure and the final external verification still execute. Use no new tests.

Run `python -B dev/tools/test_graph.py coverage BASE HEAD` for the committed implementation and resolve incomplete comparisons. Follow the standing prose gates for this plan and run `python dev/tools/claim_check.py` on it before committing. Graph refreshes use committed inputs and follow the testing rule.

## Implementation assertion account

Before the Windows run, the edited case was compared with its prior version.
All assertions remain unchanged except that the zero-file run and original
receipt origin and sequence comparisons execute once after one unrelated
commit instead of nine times. The separate retention test is unchanged. The
case still checks initial gaps and approval refusal; one admitted concurrent
acquisition and its output; retained receipts, native skips and missing runtime
origins; newer matching failures and the publication race; retry and read-only
verification; missing receipt and canary behavior; guarded body, promise and
document changes; the direct named pytest failure; and the unregistered skip.
All graph CLI calls remain external except the original race injection. Timing
prints report the concurrent acquisition and each external graph command. The
300-second acquisition wait is provisional: the earlier 45-second wait expired
on Windows, and the measured run will determine whether this bound is suitable.

## Windows implementation evidence

At `2c65ca91b`, the first external verification exceeded its 45-second
fixture wait; the named case failed after 48.53 seconds. Commit `76a8ee0b`
raised that test-only wait to 300 seconds. At `25873428`, the named case ran
on native Windows with `C:\ProgramData\miniconda3\envs\cairn\python.exe`
using `-u -m pytest -s -q -p no:cacheprovider
tests/test_test_graph_port.py::test_documented_release_verdict_keeps_only_complete_named_receipts`.
The outer 1,500-second bound ended it at 1,500.32 seconds with exit 124. The
concurrent acquisition finished in 160.6 seconds and admitted one attempt.
The unrelated commit carried the original receipt with zero test files run;
the newer failure left a gap. The race, retry, canary, direct named pytest
failure, and guarded body, promise and removed-input checks executed. The last
unregistered-skip acquisition was still running, so its assertion and final
external verification did not complete. External commands took 21.1 to 157.2
seconds each; repeated graph startup and verification consumed the run. The
remote cleanup left `C:\Users\cairn\temp\cairn-remote-270z7ml1` after a
PermissionError. Stop for Maintainer direction as required by this plan.

`python -B dev/tools/test_graph.py coverage c3b00e0c4 76a8ee0b` exited 0 and
reported the changed test with no incomplete comparison. Scoped claim, link,
snippet and Cairn checks passed for the assertion account. No full Windows
pass or release certification was recorded.

## Maintainer direction — 2026-12-10

In response to the proposed single 35-minute named receipt run and launcher
repair, the Maintainer said: “Go ahead with the windows issues”. Run the
existing receipt case once with a 2,100-second outer bound and record its result.

## Authorized Windows retry

At `31c05fa0`, native Windows ran the same named pytest case and command
recorded above with `C:\ProgramData\miniconda3\envs\cairn\python.exe` and a
2,100-second outer bound. It passed: one test in 1,665.75 seconds; the wrapper
reported 1,666.41 seconds and exit 0. The two concurrent acquisition attempts
completed in 172.1 seconds and admitted one attempt. The single unrelated
commit preserved the receipt origin and sequence without rerunning the target;
the newer matching failure left a certification gap. The direct named pytest
failure and final external verification executed. The final unregistered-skip
acquisition took 179.6 seconds and its external verification 46.3 seconds.
This is a focused test result, not release certification.

## Plan review -- Codex (Reviewer) -- 2026-12-10

No findings. The plan follows Decision 2 and preserves the fixture's real
verification while allowing a shorter run. Whether the edited case finishes
within 25 minutes remains unmeasured on Windows.

I read the plan at `285b3de0`, Decision 2 and its proposal review, the receipt
case and its fixture, and the applicable testing and protected-surface rules.
The case checks the original receipt after each unrelated commit and runs a
separate direct pytest failure; the plan keeps those checks with one commit.
I did not run the case or measure Windows timings.

**Foundations**

1. **What already exists?** The receipt case already runs real external graph commands and has a separate in-process race injection. The retention case separately covers the old snapshot cap.
2. **Is the arc complete?** The plan accounts for the existing assertions, the scratch checkout's verification, the Windows bound and the required coverage comparison. No production or doctrine change is in scope.
3. **Is there a simpler set of changes, including fewer tests?** First try one unrelated commit and a measured bounded wait; keep the external commands if that finishes in time. The plan adds no tests.

## Author response — Codex (Implementation) — 2026-12-10

The review found no issues. The Windows timing remains to be measured during implementation.

## Plan costs

Overall coverage is unknown. Recent attribution recovery was partial. 14295 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| closeout | gpt-6.2-sol | high | 2 | 150145.6 | none | unknown |
| code review | gpt-6.2-sol | high | 12 | 912800.4 | none | unknown |
| implementation | gpt-6.1-terra | medium | 298 | 1900106.6 | none | unknown |
| disposition | gpt-6.1-terra | medium | 5 | 96361.8 | none | unknown |
| plan-review | gpt-6.1-terra | medium | 9 | 42682.8 | none | unknown |
| plan | gpt-6.1-terra | medium | 15 | 73679.4 | none | unknown |

Commits: 12 before the archive commit (changed the plan or name it).

## Code review -- Codex (GPT-6.2 Sol, Reviewer) -- 2026-12-10

I found no open issue in the receipt change. It still runs two concurrent external acquisition commands and checks that only one acquires the work. The one unrelated commit preserves the original receipt, including its origin and sequence, with zero test files rerun. The subsequent matching failure still leaves a certification gap.

**Foundations**

1. **What already exists?** The existing case still uses external graph verification and the existing scratch checkout. A separate test covers retention.
2. **Is the arc complete?** The final 35-minute run completed the direct named pytest failure and the last external verification. Both appear in the saved Windows log.
3. **Is there a simpler set of changes?** The test removes eight repeated unrelated commits and raises its fixture waits. The one-commit assertion covers the intended behavior with fewer Git and graph commands.

I read the committed test change through `31c05fa0`, the recorded coverage comparison, and the Windows result in `18a4bf03`. I did not rerun the named test. This result covers the named case on the configured Windows VM. Planned symbols checked. There are no new public symbols.
