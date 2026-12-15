# Keep only end-to-end graph checks in the release suite

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: dev/rules/testing.md, dev/rules/protected-surfaces.md, dev/rules/working-agreements.md

## Decision summary

Reduce `tests/release/test_test_graph_port.py` from 68 cases to a target of 15 by keeping only checks that need real process boundaries, merging duplicates and testing the remaining Promises directly.

Keep the file release-only on Mac, Linux and Windows. Give the direct checks narrow development guards. That changes which tests run for an edit to Cairn. The graph’s selection algorithm, the answers the tests expect, host requirements and criteria for saving or accepting results stay the same.

## Context

I read all 46 test functions at `8179d06ae`. The file copies the tools into a temporary Git project. It never runs the installer. Counting the parameter rows gives 63 cases that request that project. I counted 128 calls to the command helper in the source. The number executed depends on branches and loops.

The latest saved file times were 24 min 42 s on Mac and 27 min 37 s on Linux with Python 3.13.13, and 51 min 59 s on Windows with Python 3.13.17. Windows failed two timeouts. These are different runs, not a speed comparison. All three saved development selections excluded the file. I added it explicitly after the project copy gained `_bounded`, then repeated it on retry.

## Proposal

### Keep these real interactions

Line numbers below identify the original tests in the release file at the revision above. Each row says what would escape a direct call.

| Lines | What still needs a real process | Target cases |
|---|---|---:|
| 174, 196 | Start a fresh project with a source folder and with a package alias. Keep the competing outside package. A correct configuration can still import the wrong code. | 2 |
| 229, 811 | Use two workers. Check failure, skip and teardown reporting, and separately observe a completed file saved while another runs. | 2 |
| 240 | Run through the local half of Remote. Observe the child’s temporary folder, cleanup and recorded result. | 1 |
| 262, 279, 288, 939 | Keep real pytest startup for configured workers, a missing plugin, both strict launch refusals and an extra target. Setup must never run. Use tiny inputs, without a full graph run for a plugin refusal. | 5 |
| 366, 470, 526 | Run one ordinary-to-release-to-spot workflow. Separately check a clean startup and rejection of an untracked initializer before import. | 2 |
| 782, 834 | Interrupt a real run and a resumed run. Inspect what survived on disk and what remains to run. | 2 |
| 1054 | Change guarded data during a real private checkout. Prove the child reads the original, the caller shares the store, stale results stay out and the checkout disappears. | 1 |

Use a small committed roster containing exactly the intended files. Remove the fixture rewrite of `release.py` at line 334. Share the first successful acquisition across the release and spot checks. Preserve the real stale release-only launch, ordinary pass reuse, saved native skip, seeded sample including a release-only file, shuffled execution and unchanged graph bytes. Check other outcomes directly. Keep the strict startup test’s target valid when retiring its current target at line 544.

### Remove repeats and move only distinct assertions

* **First run, lines 544, 868 and 1497.** Check fresh storage once on the first successful run above, before a second command could repair it. This carries out the already accepted [fresh-store merge](2026-12-14-astra-remaining-tool-tests.md) once. Keep the summary, log identity, failure and missing-result distinctions through the direct runner checks.
* **Environment, lines 916, 1012 and 1027.** Reuse the preview and counting checks in `tests/test_test_graph_store.py:764` through line 802. Delete repeated setup and previews. Still prove wrong approval starts nothing, correct approval launches the requested files, confirmation works and a failed environment check stops the target.
* **Skips, lines 366, 1599, 1608 and 1656.** Reuse the skip-policy inputs at `tests/test_test_graph_store.py:539` and the verdict checks at line 945. Retain ordinary omission and named deselection. Replace the recorder at line 1636 with a direct check through `cli.main`. An ordinary skip must never remove a required file from either release check. Its missing result must block both release and sampling.
* **Selection, lines 622 and 1549.** Reuse the folder, comment and Markdown cases in `tests/unit/test_test_graph_select.py:496`, line 1024 and line 1055. Call `select_tests` and `result_keys` for template edits and unreadable inputs. Keep string contents and malformed source in the digest checks. Compare digests across Python versions with small interpreter calls outside the environment checks.

### Call the owner of each remaining Promise

| Original lines | Direct check and destination |
|---|---|
| 304, 1124, 1166, 1215, 1299, 1310, 1337, 1429 | In `tests/test_test_graph_store.py`, use `write_board`, `read_board` and `merge_run` with a temporary store. Keep actual locks, competing writers, failed replacements and rollback. Use `run_ordinary` for replacement during a run, newer formats and competing results. |
| 599, 1688 | In `tests/test_test_graph_git_reads.py`, use real Git attributes and `read_worktree`, then check selection, keys and admission. Keep code, data, batch files, actual edits, global conversion and untracked inputs distinct. An oversized old source must stay stale. |
| 694, 721, 1504, 1617 | In `tests/contract/test_test_graph_roster.py`, compare exact ordinary, named and cross-platform membership, approvals, missing and malformed rosters and skip precedence. Keep the release-only exclusion. |
| 454, 544, 735, 782, 811, 868, 879, 916, 954, 1012, 1027, 1054, 1115, 1529 | Use `run_ordinary`, `settings_hash`, `board_report`, `replay` and Python’s `fold_results` for admission, logs, replay, expected failures, resume and withheld passes. Keep the unaccepted environment, changed checkout, newer failure and unreadable guard controls. Check all five caller-edit outcomes directly. |
| 366, 470, 1656 | Use `run_release`, `skip_gap` and `run_release_spot_check` for reuse, stale ordinary results, missing skip details, all-skipped requirements, rounding, failed samples and no writes. Keep the 11-file sample calculation here. |

Proposed paths: `tests/test_test_graph_run.py` for ordinary runs and saving results, and `tests/test_test_graph_release.py` for release decisions on small prepared inputs.

Register both in the unit tier in `pyproject.toml`, outside the `tests/unit/` environment checks. Reuse the small project and saved-result setup at `tests/test_test_graph_store.py:256` and line 276. Share only the pieces both files need through `tests/_graph_fixture.py`. Supply results at the execution boundary. Let the real graph decide what runs, passes and persists. Use `cli.main` in process only for command behavior. Never copy the graph or start another graph in the direct tests.

## Rationale

A refused write needs a real destination and its previous bytes. It gains nothing from installing a sample runner or launching pytest. Conversely a fabricated worker report cannot show that a live worker published a result before a crash. That distinction determines where each check belongs.

## Alternatives considered

Splitting the same commands across files preserves their cost. Deleting the file loses evidence of import order, worker behavior and interruption. Moving every case into development would charge routine edits for the same work.

## Documentation / doctrine surface

Only Cairn’s tests, their Guards, shared test setup and tier registration change. Keep the release roster, protected tests, native marks and shipped tools intact. No changes to doctrine or adopter instructions. Standard tier fits because moving guards changes which development files an edit selects.

## Evidence / verification plan

I inspected source and saved results without starting tests for this proposal. Compare the original assertions, refusal classes and controls with their destinations. Name each surviving public owner in Guards. Use whole-file reasons only where allowed. Require fewer cases across all affected files and fewer graph launches. Report both counts.

After committing, run coverage and use the selector for development checks. Never append graph-port to that list. Record its next normal release run on each host, including elapsed time, failures and skips. The target of 15 is a design estimate. Runtime savings remain unmeasured.

## Signals the change is wrong

Stop if the direct check supplies the decision it claims to verify, a failure can now publish a pass, a required file disappears, or an important check loses its only trigger. Keep the smallest real interaction that exposes the fault.

## Review -- Codex (Reviewer) -- 2026-12-14

**Tier**: usual

The proposal aims to keep the process boundaries that reveal integration failures while reducing repeated work and keeping decision checks close to their owners. I found one behavior whose proposed replacement is not yet specific enough to establish that it survives.

**Finding 1.** The existing test at line 1027 changes a committed runner file and checks that a run automatically executes the canary before the requested target; it also checks that a failing canary stops the target. The proposed reuse at `tests/test_test_graph_store.py:764` checks a preview, not execution. The proposal names a failed environment check and requested-file launch, but does not explicitly retain the successful automatic canary execution after a committed runner edit. Specify a direct run check that observes both canary and target execution in that case, as well as the failing-canary stop, without supplying the admission decision itself.

**Finding 2.** The verification plan says to use the selector and never append the release file. Clarify that the selected set is run unchanged, including this file if the graph selects it. The Maintainer's instruction is: “Do not override the test graph for test selection”. Omitting an already selected file would override it; avoiding an extra manual addition does not require that omission.

**Foundations**

1. **Should this happen as framed?** Reducing repeated process launches fits the stated cost, provided each retained direct check exercises the real decision and keeps its trigger.
2. **How does it fit the project?** It builds on the store and selector checks and changes guards and tier registration, which require the proposed Maintainer Decision.
3. **Best alternative.** Keep the existing release file and simplify its fixture and repeated workflows in place; this avoids moving guards but may leave more process cost.
4. **What would show it wrong?** A lost public behavior or guard trigger, fabricated decision, or failure to reduce total cases and launches would undermine the change.

I read the proposal at `5ce81ba0b`, the review and testing rules, the release test's relevant source, and the named store preview checks. I did not compare every assertion to its destination or measure runtime. I ran no tests or graph commands.
