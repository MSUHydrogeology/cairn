# Plan: Restore the shared Windows test runner

**Source proposal**: dev/proposals/archive/2026-12-09-codex-shared-windows-runner.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: [Testing](../../rules/testing.md), [Protected surfaces](../../rules/protected-surfaces.md), [Certifying runs](../../rules/certifying-runs.md)

## Build summary

Restore bounded Python test execution and saved graph results on Windows through the shared launcher.

## What exists

- `run_child` in `dev/tools/_test_graph/languages/native.py` holds the timeout, merged output cap, watcher, process-group cleanup and optional report descriptor. `launch_pytest` in `dev/tools/_test_graph/languages/python/runner.py` uses it with live echo and without a report descriptor. Python's existing result file then goes through the graph's usual validation. The adopted copy lives under `templates/modules/default-on/_test_graph/languages/native.py`.
- `install_worker_job` in `dev/tools/code_map.py` and `_worker_job` in `dev/tools/git_read.py` create an unnamed Windows Job Object, set kill-on-close and enroll a trusted worker before it runs the requested work. Reuse those ordering and handle patterns. Their current interfaces own their tool's worker and cannot confirm that all descendants of this launcher have exited. Keep the Windows adapter private to `native.py`; importing the protected Git or code-map machinery would add unrelated policy and an installed dependency.
- The [remote plan](../2026-12-09-ship-the-vm-tool.md#implementation-and-host-evidence-partial-2026-12-09) records a Windows preview that exited 0 and a real run that exited 4 with WinError 32 and no graph result at `1c4eed307`. A disposable native Windows child probe then hit missing `os.pread` and missing `os.killpg`. The probe confirms a launcher defect. The process holding the checkout during the remote failure has not been identified.

## The work

1. **Prepare and contain the Windows launch.** Keep the work in `native.py` and its byte-identical twin. Keep one public `run_child` and one polling and watcher loop. The Windows branch starts a fixed trusted helper with the active Python in isolated mode and a gate on its input. The helper waits before it starts the requested program. The parent creates and owns an unnamed, non-inheritable job with kill-on-close and no breakaway permission, assigns the helper, and releases the gate only after assignment succeeds. A closed gate means exit without starting the program. Keep the target's original arguments, environment, working directory and input bytes. Pass those as data, with the target input separate from the gate. Use the private temporary directory for file-backed inputs so a blocked startup cannot hang the supervisor on a large pipe write. Keep Windows API bindings, the fixed helper and the protocol private to the owner module. Use only the standard library. Preserve target exit status and distinguish a target that could not start from a target that returned a nonzero code.
2. **Bound output and cleanup.** On Windows use an independently opened reader of the merged output file. Seek the reader only, check size before each bounded echo and after descendant cleanup, and advance the read cursor by bytes actually read. Retain watcher cadence and the timeout while output arrives. Preserve POSIX `pread`, `start_new_session`, process-group cleanup and report descriptor. The Windows branch refuses `report=True` before a launch. On any Windows exit path, terminate the owned job as needed and, while holding its handle, check that its active-process count is zero within a finite cleanup deadline. Reap the helper and close handles before reading final output or deleting files. If launch, assignment, termination or confirmation fails, report the failure and return no result. An already assigned remote-service process may allow a nested job. If Windows refuses enrollment, exit before releasing the gate. Handle an exception between starting and enrolling the helper by closing the gate and reaping it within the cleanup budget. Do not rely on closing a job handle alone to prove that termination has finished.
3. **Coordinate and ship.** Claim both native files only after coordinating their edits with [graph-trusts](../2026-12-09-graph-trusts-what-the-project-trusts.md). Read its latest committed edits before changing the pair. State the public launcher promises in its docstring and edit `tests/test_native_runners.py` only to keep a permanent test needed to guard a public promise that existing tests miss. Keep the POSIX report check and the graph's existing independent check triggers. At handoff run the read-only `test_graph.py coverage BASE HEAD` on the committed change and resolve incomplete comparison evidence.

## Scope check

The Maintainer accepted the standard-tier proposal in `7c6f735bc`. The Windows Python test path, output and time limits, descendant cleanup and the one-file remote rerun are the scope. Language enablement, remote transport and deletion rules, graph selection, evidence validation, certification, and governing doctrine are outside this plan. The transport's existing completion step owns the historical smoke record. Record new measurements in this plan and give the remote owner the exact evidence to close that step.

## Shown working

- On macOS with the canonical Cairn Python, run the existing `tests/test_native_runners.py` cases `test_child_is_bounded_and_scrubbed` and `test_run_child_reports_progress_and_echoes_output`, plus the affected Python graph path. The POSIX check covers stdin, the optional descriptor, launch failure, timeout, output refusal, echo and the watcher. Compare the two native file copies and run the applicable standing checks.
- On Windows ARM64 with the canonical Cairn Python, run focused launcher checks through `run_child`. Verify binary output from both streams arrives before exit and matches the final bytes. Check timeout, oversized output before echo, and a watcher that interrupts a live child. For normal completion and forced cleanup, use a child that starts a descendant which opens a disposable file with Windows sharing that denies deletion. Synchronize on the descendant having opened the file, then require removal immediately after launcher completion. A failed job enrollment must prevent the target from starting. Use a disposable probe where a permanent test would duplicate an existing promise check.
- In the Windows public launcher check, have the target report its arguments including an empty argument and an argument with spaces and quotes, a supplied environment value, its working directory, and the bytes it read from nonempty binary stdin. Verify a missing program raises the start error and a target that starts and exits nonzero returns that code.
- On the committed fix, use `remote.py sync windows` and the configured `cairn-remote-windows` launcher. Preview `python -B dev/tools/test_graph.py run --launcher cairn-remote-windows --files tests/unit/test_environment_canary.py --preview` from the canonical macOS interpreter, then use the same command without `--preview` for one real run. Record the one-file count before starting it. Verify exit 0, the saved one passing file with six passing cases if the file is unchanged, and cleanup of the owned checkout. Record commit, host, interpreter, the command and observed result. A remaining checkout-sharing failure keeps this step open. Refresh affected graph results through the established batch process, scoped to named files.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Recent attribution recovery was partial. 13344 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| archive | gpt-6.2-sol | high | 3 | 55901.6 | none | unknown |
| implementation-evidence | gpt-6.2-sol | high | 7 | 112438.8 | none | unknown |
| code-review-fix | gpt-6.2-sol | high | 18 | 290091.2 | none | unknown |
| implementation | gpt-6.2-sol | high | 41 | 662501.2 | none | unknown |
| code-review | gpt-6.1-terra | medium | 6 | 32489.4 | none | unknown |
| plan-review | gpt-6.1-terra | medium | 15 | 82725.8 | none | unknown |
| plan-response | gpt-6.2-sol | high | 3 | 40427.2 | none | unknown |
| plan | gpt-6.2-sol | high | 18 | 247042.4 | none | unknown |
| proposal-response | gpt-6.2-sol | high | 10 | 97326.4 | none | unknown |
| proposal | gpt-6.2-sol | high | 23 | 221114.8 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-codex-shared-windows-runner.md&#58; decision | gpt-6.2-sol | high | 32 | 905791.6 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-codex-shared-windows-runner.md&#58; proposal-review | gpt-6.1-terra | medium | 7 | 32429.8 | none | unknown |

Commits: 8 before the archive commit (changed the plan or name it).

## Plan review -- Codex (independent Reviewer) -- 2026-12-09

**Finding:** The Windows evidence does not check the new helper's transfer of arguments, environment, working directory and input bytes, or distinguish a target that fails to start from one that exits nonzero. The existing `test_child_is_bounded_and_scrubbed` exercises stdin and launch failure on POSIX and requests a report descriptor, which the plan explicitly refuses on Windows. A helper could drop or alter Windows inputs, or confuse these exit cases, while the listed Windows checks pass. Add one focused Windows public `run_child` check that has a target report received arguments, environment, working directory and nonempty binary stdin; also check a missing target and a target that exits nonzero. Keep a permanent test only if existing public-promise coverage misses it.

I reviewed plan commit `55746bab0`, its accepted proposal, `run_child`, the Python caller, the named existing tests, and the existing Windows Job Object helpers. The trusted helper gate places target startup after successful job assignment; the parent owns the non-inheritable job and must confirm zero active processes before reading final output or deleting files. The plan refuses an enrollment that Windows does not permit, including under an existing job. The proposed held-file checks exercise normal and forced descendant cleanup. I did not run code or a Windows host; actual API behavior and remote checkout cleanup remain to be measured.

**Foundations:**

1. **What already exists?** `run_child` owns bounds and the watcher; the existing job helpers provide handle and enrollment patterns, but do not establish descendant exit for this launcher.
2. **Is the arc complete?** The plan covers the installed twin, Python graph caller, scoped remote result and cleanup, with the Windows input and exit evidence gap above.
3. **Is there a simpler set of changes, including fewer tests?** Keep one launcher and its existing POSIX path; combine the missing Windows input checks in one focused public-entry probe rather than building a second runner.

## Response -- Codex (plan author) -- 2026-12-09

The Windows public-entry probe now checks the transferred inputs and distinguishes a missing program from a target that exits nonzero.

## Code review -- Codex (independent Reviewer) -- 2026-12-09

**Finding:** Cleanup can delete temporary files without confirming that the Windows job has stopped. In `native.py`, `_windows_process` calls `job.stop(deadline)`; if termination or the active-process query fails, or the deadline expires, its `finally` closes the job and unwinds. `run_child` then exits its `ExitStack`, whose `TemporaryDirectory` attempts to delete the request, input and output files even though zero active processes was never established. Closing the job requests termination but does not prove it finished. Step 2 requires confirmation before deleting files on every Windows exit path. Retain the private directory when cleanup cannot be confirmed and report the failure; a focused failure-path check can force the confirmation to fail and verify that deletion is not attempted before confirmation.

I reviewed commit `1bd896c2f` against this plan and the accepted proposal, including both launch branches, the helper gate, job ownership, output limits, status handling, and the Python caller. The changed public `run_child` has a `Promises:` block; the new helpers are private to the module. The author reported three focused macOS checks passing with Python 3.13.13, including a two-worker graph fixture. The coordinator reported that a disposable Windows Python 3.13.17 public probe passed input preservation, merged output, start and exit distinction, timeout and output refusal, report refusal, normal and interrupted descendant cleanup, and enrollment refusal. The one-file Windows preview passed; the real canary is held pending this finding. I ran no host or behavior check, and the reported checks do not establish the cleanup failure path.

**Foundations:**

1. **What already exists?** The shared launcher still owns the polling loop and POSIX report path; the Windows helper is gated before the target starts and the parent owns its job.
2. **Is the arc complete?** The installed twin and caller are covered; failure-path cleanup and the real remote result remain open.
3. **Is there a simpler set of changes, including fewer tests?** Keep the existing job and launcher design and make failed confirmation retain the private files; check that one outward cleanup promise through the public entry.

## Implementation closeout -- Codex (Implementer) -- 2026-12-09

The shared Windows launcher and its installed twin landed in `1bd896c2f`. The review finding was addressed in `48dfa540b`. The shared launcher now retains its private directory and reports the path if it cannot confirm Windows job cleanup. The focused Windows probe forced the active-process check to fail through `run_child` and confirmed that the call refused a result and that its private files stayed in place after garbage collection. The normal and interrupted paths both released a descendant's deletion lock before returning to the caller. The remote wrapper has its own outer scratch cleanup policy.

- macOS, Python 3.13.13. The two focused `tests/test_native_runners.py` launcher cases and `tests/test_test_graph_port.py::test_two_worker_run_requires_complete_worker_collections_and_records_outcomes` passed for the initial implementation. Both launcher cases passed again after the cleanup review fix. The final launcher copies matched byte for byte, neither had an existing lock row, and `python -B dev/tools/test_graph.py coverage 77a66b68e 48dfa540` exited 0 with ten caller or guard rows and no incomplete comparisons.
- Windows ARM64, Python 3.13.17, commit `48dfa540b`. The disposable public launcher probe passed argument round-tripping, including quoted, escaped and empty arguments, the supplied environment and working directory, all 256 binary input byte values, and live merged binary output. A started program returned 7, a missing executable raised the start error, and a report-descriptor request was refused. The probe also passed timeout and output caps, watcher interruption, enrollment refusal before target start, descendant lock release and retained scratch on failed cleanup confirmation.
- At the same Windows commit, `test_graph.py run --launcher cairn-remote-windows --files tests/unit/test_environment_canary.py --preview` exited 0 with one named file among 108 applicable files. The real run without `--preview` exited 0. Six pytest cases passed in 4.08 seconds. A direct read of the Windows format-12 store confirmed the saved pass for the one file at this commit with zero skips. The owned graph and remote private checkouts were gone. This was a one-file graph update.

Remaining: The remote wrapper independently reported outer scratch left behind. Read-only inspection found 71 files, 58 directories and six links, including 14 read-only Git objects belonging to test fixtures. Home: [the remote tool plan](../2026-12-09-ship-the-vm-tool.md).
