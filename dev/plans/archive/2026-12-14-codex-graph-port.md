# Plan: Keep end-to-end graph checks at release

**Source proposal**: dev/proposals/archive/2026-12-14-codex-graph-port.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-14
**Reviews**: plan usual fb8f562bf (Codex, 2026-12-14); code usual 8cbeb12ff (Codex, 2026-12-14)
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md), [Working agreements](../../rules/working-agreements.md)

## Build summary

Reduce the graph port release suite while preserving its distinct checks at their owners.

## What exists

At fd9ab8b38 I read the accepted proposal and the test inventory. The release fixture copies the graph into a temporary Git project and launches commands; it does not install Cairn. The proposal records 68 cases, 63 requesting that project, and 128 command-helper calls in source. The saved file times were 24 min 42 s on Mac, 27 min 37 s on Linux and 51 min 59 s on Windows; the Windows run failed two timeouts. These are different runs, not a speed comparison. The proposed 15 release cases and runtime savings are estimates, not measurements.

I checked the existing `project` and `_record_passes` setup in `tests/test_test_graph_store.py`, the selection cases in `tests/unit/test_test_graph_select.py`, and the roster and Git-read suites. Reuse their inputs and assertions where they already answer the same question. Share only setup needed by both new direct suites. The direct suites supply execution results at the boundary; the real graph still decides admission, selection, verdict and persistence. They do not copy or launch another graph.

**Planned symbols.** No new public production symbols. Test helper names are chosen during implementation; shared private helpers have these jobs:

| Symbol | Job |
|---|---|
| Shared project fixture | Reuse the store suite's small committed project in both direct suites; do not create another graph copy. |
| Shared saved-result helper | Reuse the store suite's result-key and saved-pass setup for prepared inputs to both suites. |

Extend the existing `tests/_graph_fixture.py` with the shared setup. Use it in `tests/test_test_graph_run.py` for ordinary runs and `tests/test_test_graph_release.py` for release decisions.

## The work

1. In `tests/release/test_test_graph_port.py`, keep two fresh-project import checks including the competing outside package; two-worker outcome reporting and publication while another worker runs; local Remote temporary-folder, cleanup and result evidence; configured-worker and missing-plugin refusals, both strict launch refusals and extra-target refusal before setup; one ordinary-to-release-to-spot workflow, clean startup and untracked-initializer refusal; real interruption and resumed interruption; and the private-checkout guarded-data scenario. Use a small committed roster with exactly the intended files. Remove the fixture rewrite of `release.py`. Share the first successful acquisition between release and spot checks. Preserve stale release-only launch, ordinary pass reuse, saved native skip, seeded sample including a release-only file, shuffled execution and unchanged graph bytes. Keep the strict startup target valid after retiring its present target. The expected grouping is 15 cases, not a license to lose a distinct outcome.
2. On that first successful run, before any second command, retain all three fresh-store assertions from `test_fresh_repository_creates_only_the_new_store`. This implements the shared accepted merge in `dev/proposals/archive/2026-12-14-astra-remaining-tool-tests.md` once. Retain summary, log identity, failure and missing-result distinctions in direct runner checks.
3. In `tests/test_test_graph_store.py`, reuse preview and count checks for environment admission and skip-policy inputs and verdict checks. Prove wrong approval launches nothing, correct approval launches requested files and confirmation works. After a committed runner edit, observe automatic canary execution before the target; separately prove a failing canary stops it. Use real admission. Use `write_board`, `read_board` and `merge_run` with a temporary store for locks, competing writers, failed replacement and rollback. Use `run_ordinary` for replacement during a run, newer formats and competing results. Keep actual locks and destination bytes.
4. In `tests/test_test_graph_git_reads.py`, use real Git attributes and `read_worktree`, then check selection, keys and admission. Keep code, data, batch files, actual edits, global conversion and untracked inputs distinct; oversized old source remains stale. In `tests/contract/test_test_graph_roster.py`, compare exact ordinary, named and cross-platform membership, approvals, missing and malformed rosters and skip precedence, including release-only exclusion. In `tests/unit/test_test_graph_select.py`, reuse folder, comment and Markdown cases; call `select_tests` and `result_keys` for template edits and unreadable inputs. Keep strings and malformed source in digest checks, and compare Python-version digests using small interpreter calls outside environment checks.
5. In the new run suite use `run_ordinary`, `settings_hash`, `board_report`, `replay` and Python's `fold_results` for admission, logs, replay, expected failures, resume and withheld passes. Keep unaccepted environment, changed checkout, newer failure and unreadable guard controls and all five caller-edit outcomes. In the new release suite use `run_release`, `skip_gap` and `run_release_spot_check` for reuse, stale ordinary results, missing skip details, all-skipped requirements, rounding, failed samples and no writes; retain the 11-file sample calculation. Retain ordinary skip omission and named deselection. Exercise the command behavior through `cli.main`; an ordinary skip cannot remove a required file from either release check, and its missing result blocks release and sampling.
6. Register the two new suites in the unit tier in `pyproject.toml`, outside `tests/unit/` environment checks. Give direct checks narrow development Guards naming their surviving public owners; use whole-file reasons only where permitted. Keep the port file release-only on Mac, Linux and Windows. Preserve the release roster, protected tests, native marks and shipped tools. No doctrine surface changes.

## Scope check

This is the accepted standard proposal. The first-run merge also fulfills the named accepted row in the remaining-tool-tests proposal; it is not a second reduction. The graph's selection algorithm, expected answers, host requirements, and criteria for saving or accepting results stay unchanged. Stop if a direct check supplies the decision it claims to verify, a failure can publish a pass, a required file disappears, or an important check loses its only trigger. Keep the smallest real interaction that exposes the fault.

## Shown working

Compare every original assertion, refusal class and control against its surviving destination. Count cases across all affected files and graph launches before and after; both must decrease. The target release count is 15. Record actual counts and explain any difference. Run coverage after committing and use the selector for development checks. Run its selected set unchanged, including graph-port if selected; add or omit no files manually. Run applicable standing prose checks. Record the next normal release run on each host with elapsed time, failures and skips; until then runtime savings remain unmeasured. Follow the existing independent security triggers and protected checks.

The retained release suite shows real process boundaries; the named direct suites show storage, Git reads, roster, selection, ordinary runs and release decisions. Existing skip and selection tests are positive controls for reuse. No scientific observation is claimed. I did not run tests or the graph while drafting this plan.

## Costs

The work moves assertions into several suites and adds shared setup, so it costs implementation and review time and makes routine development run the newly guarded direct checks. The exact added development time is unknown. The saved release times above describe the old suite, not a prediction; measure the next normal release on each host. Maintaining the shared fixture has an ongoing cost, so keep only setup both new suites need. The plan's measured agent and test costs are collected at archive.

## Implementation closeout — Codex, 2026-12-14

I traced the old 46 functions through the routes in steps 1–5 at `7ff61926b`. The process suite keeps 12 functions and 15 cases, down from 68 cases. It still starts real workers, interrupts processes and checks a release and its spot sample. All three store checks precede the next run. Direct cases added across Git reads (8), roster (2), selection (1), ordinary runs (12), release (3) and store (18) bring the seven-file count from 277 to 268. The shared first-run merge counts once. The controls still exercise real locks and Git conversions, all five caller changes, missing skip evidence, failed sampling and withheld writes. The release fixture no longer rewrites the runner.

I counted 128 calls to `_test_graph` in source before and 25 after, or 201 and 25 when expanded by case. These are static counts. The selector excluded the release file. Record actual runtime, failures and skips on Mac, Linux and Windows at the next normal release check under Cut Step 5.

Two direct test setups failed on Mac and Windows. In `6b9c02773` I kept the source root in the example and used an import the graph can resolve. The assertions stayed in place. Graph coverage reported no new missing or unresolved guards. At `459ba18dc` the combined selector output had 44 distinct files. The graph ran 24 stale files on Mac with Cairn Python 3.13.13 and saved all 24 passes (1,297 cases passed and two skipped). Windows Python 3.13.17 passed all three files selected for the correction (142 cases passed and two skipped). I did not run a Linux or release suite for this change.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on 2026-12-15 UTC was 65.0% (1,993 of 3,066 recorded replies assigned to a plan or proposal). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| closeout | gpt-6.3-astra | frontier | 6 | 322514.8 | none | unknown | none |
| revise | gpt-6.3-astra | frontier | 46 | 3554254.4 | none | unknown | none |
| verify | gpt-6.3-astra | frontier | 10 | 617094 | none | unknown | none |
| code-review | gpt-6.3-astra | frontier | 16 | 837930 | none | unknown | none |
| code-review | gpt-6.1-terra | medium | 9 | 48382.6 | none | unknown | none |
| implement | gpt-6.1-terra | medium | 11 | 90043.65 | 697.5 s | unknown | 16 |
| implement | gpt-6.3-astra | frontier | 61 | 4808151.2 | 697.5 s | unknown | 16 |
| plan | gpt-6.3-astra | frontier | 6 | 603383.2 | none | unknown | none |
| plan-review | gpt-6.1-terra | medium | 18 | 83662.55 | none | unknown | none |
| plan | gpt-6.1-terra | medium | 16 | 91309.3 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-14-codex-graph-port.md&#58; decision | gpt-6.3-astra | frontier | 3 | 155383.2 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-14-codex-graph-port.md&#58; proposal | gpt-6.3-astra | frontier | 36 | 3046232.4 | none | unknown | none |

Commits: 13 before the archive commit (changed the plan or name it).

## Plan review -- Codex (independent Reviewer) -- 2026-12-14

**Foundations:**

1. **What already exists?** The committed `tests/test_test_graph_store.py:256` and `:276` provide the small project and saved-pass setup. I also searched the graph tests for project fixtures and saved-result helpers; `tests/unit/test_test_graph_select.py:151` has a separate selection fixture. The plan reuses the store setup for the two new suites.
2. **Is the arc complete?** The plan names the affected tests, registration, guards and retained release processes. The accepted proposal keeps shipped tools and the release roster unchanged. The plan requires the selector's complete set, including the port file if selected.
3. **Is there a simpler set of changes, including fewer tests?** The plan combines the first successful acquisition and reuses existing checks. I found no further cut that I can establish preserves the accepted outcomes from this read.

I compared the plan with the accepted proposal and read the original private-checkout, failed-write, environment and line-ending cases and their proposed owners. I found no concrete plan finding. The assertion-by-assertion comparison and actual case and launch counts remain implementation work. I ran no tests or graph commands, so I have not established that the direct checks can exercise every outcome or that runtime will fall.

## Code review -- Codex (independent Reviewer) -- 2026-12-14

**Findings:** none.

I compared the accepted proposal and plan with the implementation at `7ff61926b`. I traced the real release and spot workflow, first-store assertions, real interruption and guarded-data cases, and the direct checks for admission, caller edits, release skips, selection, roster membership, Git line endings and store writes. The direct checks supply execution outcomes while the graph makes the admission and persistence decisions. I checked the changed case names and assertions against their previous owners, and searched for the shared fixture and saved-pass helper: the store and release suites reuse the latter. I found no concrete lost outcome in the cases I traced.

I read the coverage output and the selector and preview evidence in `/private/tmp/cairn-test-edit.aut5ELdo`. The macOS selected run was still in progress when I reviewed it; it had reached 12% of 1,778 items. I did not run permanent tests, independently verify every old assertion, or run on Linux or Windows. The plan's comparison, counts and completed selected-run evidence remain to be recorded. The next normal release runs on each host remain necessary to measure time and expose host-specific failures.
