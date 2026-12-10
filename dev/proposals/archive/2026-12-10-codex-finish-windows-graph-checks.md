# Finish the remaining Windows test graph checks

**Author**: Codex (Strategy)
**Status**: accepted
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-10
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/certifying-runs.md`

## Decision summary

Both Windows repairs are accepted at standard tier. Decision 1 covers existing launcher tests. Decision 2 covers one existing receipt test and uses one unrelated commit.

The two decisions below can be accepted separately. Both involve existing tests. The runner change affects which cases the graph expects on each host, and the receipt change needs a plan that accounts for the original assertions.

## Decision 1. Run portable launcher checks on Windows

In a nine-file Windows run at `dd93740bb`, 382 cases passed, 34 skipped and 22 failed with Python 3.13.17. All 22 failures were in two files. The accepted Windows launcher supports the shared Python path. The POSIX inherited report descriptor, an open file the runner passes to its child for results, is intentionally refused on Windows. The Windows plan already tested that refusal and Windows process cleanup through `run_child`. [Windows runner plan](../../plans/archive/2026-12-09-shared-windows-runner.md) · [Launcher](../../tools/_test_graph/languages/native.py)

- In `test_interpreted_rows.py`, reuse `place_program` for the launcher fixture. Keep the checks for argument forwarding, environment, exit status, and refused launches on Windows. Use an invalid executable file for the `plain-file` case on Windows and keep the permission case on POSIX. Make the self-hash check read the path passed as `sys.argv[0]` so the fixture examines the executable. Keep the existing checks for process exit and for a launcher that changes during the run. If their POSIX mechanisms cannot be replaced with equivalent evidence, scope those specific cases and cite the Windows coverage by promise. [Interpreted cases](../../../tests/test_interpreted_rows.py) · [Executable fixture](../../../tests/_windows_programs.py)
- The seven failing `stub_repo` cases under `One child per file, progress and parallel files` use the inherited report descriptor in their launcher. Classify the calls before marking the cases. `stub_repo` is also used by Python checks that already passed, so mark at the case level. Make the JavaScript identity check portable if its version probe is the only dependency on a shell script. [Interpreted cases](../../../tests/test_interpreted_rows.py)
- In `test_native_runners.py`, check the six failing R, Rust and package-folder cases against their documented POSIX inputs. For example, `host_folder` rejects colon-separated search paths, including a Windows drive path, for the Mac plugins that use it. Mark only cases that need that path contract. Keep portable assertions on Windows wherever the fixture can express the same operation. [Native cases](../../../tests/test_native_runners.py) · [Package-folder contract](../../tools/_test_graph/languages/native.py)

Limit edits to these test fixtures and the affected cases. Use the existing committed `native` test mark for a genuine POSIX requirement so the graph reads the same case roster as pytest. List every excluded case and the required host behavior in the plan. Both files are in the ordinary test tier. The plan must check whether any candidate for exclusion is a named protected guard. Keep any such case running under this proposal and bring back a separate decision if an exclusion needs Security Review. [Roster](../../../pyproject.toml) · [Protected surfaces](../../rules/protected-surfaces.md)

## Decision 2. Keep the receipt test within a usable Windows run

The existing fixture's 45-second subprocess wait for two concurrent certification commands expired on Windows at `51a72df25`. A disposable run with a longer acquisition wait saved the expected receipts and checked that the receipt survived nine newer commits. That run exceeded its 25-minute outer limit before completing the test. A different seeded-sample test was repaired and passed on Windows at `efc2b5ec3`. The long receipt test has no complete Windows result. [Receipt test](../../../tests/test_test_graph_port.py) · [Release certification plan](../../plans/archive/2026-12-09-ship-release-certification.md)

Keep the two real subprocesses for concurrent acquisition. Measure that operation and use a bounded wait appropriate to the host fixture. Assess calling the same `graph_cli.main` entry point in the current test process for repeated sequential commands, as the fixture already does to inject a newer failure during publication. Show that the same committed scratch checkout, candidate validation, stored receipts, exit codes and output checks still apply. Retain at least one external invocation through `test_graph.py` and the direct named pytest failure. Use one unrelated commit to check that the existing green file keeps its original receipt without rerunning. An unchanged file and its guarded inputs can stay green across any number of unrelated commits. The existing loop repeats that check nine times. Account for each existing assertion before running the edited case. If it still cannot finish within the 25-minute outer bound, bring back the measured remaining bottleneck. Changes belong in this test, with the production time limits and receipt policy kept intact.

## Alternatives considered

Excluding either whole runner file would drop cases that already pass on Windows. Raising all receipt waits would leave repeated work that reached the diagnostic limit. Replacing receipt replay with fake receipts would lose the proof that the runner acquires and keeps real evidence. Adding a Windows version of the POSIX report protocol would expand the shipped runner's scope.

## Evidence and verification

I read the two Windows failure logs and the cited fixture and runner code. The runs measured failures and partial progress. The proposed changes and their timing remain unmeasured. Use the existing affected cases to check each repair. Run only the touched files in the next graph batch on Windows and confirm that each specifically marked case still runs on a supported POSIX host. Check that a refused launcher leaves no result, concurrent acquisition accepts only one attempt, and a newer failure still leaves a certification gap. Verify that both runner files stay applicable on Windows.

## Documentation and doctrine

Record host requirements with the affected tests and link the decision from the release board. This is local verification work in `tests/`. The existing governed host policy and shipped documentation still apply.

## Review -- Codex (Windows proposal Reviewer) -- 2026-12-10

**Tier**: usual

The two decisions address separate Windows failures while preserving the tests that show what the runner and release verdict promise. I found one portable case among the seven using the same fixture, and a limit to what the existing in-process receipt test proves.

1. **Decision 1. Keep the preflight refusal on Windows.** The Windows traceback for `test_a_row_verify_refusal_stops_the_run_before_any_child_starts` stops at the version probe. The case expects the row's refusal before any test child starts. It never reaches the inherited report descriptor. Require a portable version probe and keep this case on Windows when classifying the other six. [Preflight case](../../../tests/test_interpreted_rows.py#L333) · [Runner order](../../tools/_test_graph/languages/interpreted.py#L283)
2. **Decision 2. Preserve the fixture's actual verifier if moving calls in-process.** The subprocess imports the scratch checkout's graph, where `_install_fixture_release` wraps the real candidate check and narrows its roster. The existing in-process race injection instead substitutes `open_candidate` and `lock_report`. The real `lock_report` checks that the loaded graph modules come from the scratch checkout. Copying the race fixture's calling pattern could keep the assertions green while bypassing those checks. Keep validation-sensitive commands external unless the plan shows that the in-process call loads the scratch graph and still executes the real candidate and module-origin checks. Use the race injection for its existing purpose. [Fixture wrapper and race injection](../../../tests/test_test_graph_port.py#L674) · [Module-origin check](../../tools/_test_graph/core/release.py#L87)

I reviewed `10288c716`, the cited runner and receipt fixtures, the roster and protected-surface rules, and three Windows logs. With Python 3.13.17, the runner log shows 22 failures, 382 passes and 34 skips. The receipt log shows the original 45-second subprocess timeout. The disposable log records a passing child test and the 1,500-second outer timeout. The child output is consistent with reaching the race injection after the nine receipt checks, since earlier calls capture their output. The nine-commit milestone also comes from the author's reported live inspection. The seeded-sample pass comes from the record in `efc2b5ec3`. I ran no graph or host checks. The duration and coverage of the proposed repairs still need measurement.

**Foundations**

1. **Should this happen as framed?** The two decisions can proceed independently after the plan accounts for the portable preflight case and preserves receipt validation.
2. **How does it fit the project?** Both build on the existing executable fixture, committed host marks and receipt test. These test edits need no production or rule change.
3. **Best alternative.** For the receipt test, time the existing phases first. If one bounded acquisition wait resolves the full run, keeping all sequential commands external avoids changes to the fixture's import and validation path.
4. **What would show it wrong?** A host mark removes a portable guard, a rewritten receipt call bypasses the scratch checkout's verification, or the full Windows receipt case still exceeds 25 minutes.

## Author response — Codex (Strategy) — 2026-12-10

1. **Keep the preflight refusal on Windows.** `test_a_row_verify_refusal_stops_the_run_before_any_child_starts` must run there with a portable version probe. Its refusal occurs before a report descriptor is used. Evaluate the other six failing `stub_repo` cases for their actual descriptor dependency.
2. **Keep the scratch checkout's verifier.** Start by timing the existing acquisition and subsequent calls. A bounded acquisition-wait change is enough if the full test verifies within the stated limit. Keep validation-sensitive commands as external calls unless a faster fixture demonstrably imports the scratch checkout's graph and still uses its real `open_candidate` and `lock_report`. The existing in-process race injection substitutes those checks for its narrow purpose. The plan may choose a faster mechanism only if the same checks and assertions still run.

The longer Windows log records an uncaptured `test_target.py` run, followed by the 1,500-second timeout. Earlier CLI calls capture their output. The uncaptured race injection follows the nine receipt checks in the fixture, so the log and order support the reported milestone. They establish partial progress. The whole test remains unverified on Windows.

## Decision -- Maintainer -- 2026-12-10

**Decision 1: ACCEPTED. Tier: standard.** Limit the plan and its Internal Review to the existing tests. Decision 2 remains open.

> Okay, I accept Windows Decision 1 at standard tier. Go ahead with the plan and review. Keep it to the existing tests. What's Decision 2?

## Decision -- Maintainer -- 2026-12-10

**Decision 2: ACCEPTED. Tier: standard.** Scope is the existing Windows certification receipt test with one unrelated commit.

> Okay, I accept Windows Decision 2 at standard tier. Go ahead with the plan and review. Keep it to the existing test and use one unrelated commit. What's the next decision?
