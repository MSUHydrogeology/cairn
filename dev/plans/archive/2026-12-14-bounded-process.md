# Plan: Share process supervision and confirm security cleanup

**Source proposal**: dev/proposals/archive/2026-12-14-claude-low-level-modules.md
**Proposal costs**: omit
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: plan usual 1e592f2af (Sol, 2026-12-14); plan security 91b2b0f12 (Astra, 2026-12-14); code usual bccf485c9 (Astra, 2026-12-14); plan security 220069e12 (Astra, 2026-12-14)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Conventions](../../rules/conventions.md), [Testing](../../rules/testing.md)

## Build summary

Give tools one way to run programs under limits and make audit and verify report when they cannot confirm that workers stopped.

## What exists

At 8cd4ea4ca I searched subprocess calls and job creation in dev/tools and dev/release. Git, Code Map, audit and the graph each build Windows jobs. Audit and verify share a wait that collects the child too early for safe group cleanup. Git observes exit while keeping the leader's process number reserved. Session checks individual lock holders. A dead leader says nothing about surviving group members.

**Planned symbols.** Each public job below is its Promises text.

| Symbol | Job |
|---|---|
| pid_alive, _windows_pid_alive | Extend Session's checks. Return true, false or unknown for a local process number. Windows queries the process without sending a signal. |
| select_posix_wait_observer, validate_posix_wait_observation, InspectionError | Move Git's checks. Bind before launch, observe without collecting the child and reject unavailable, invalid or failed observations with the original reason. |
| _DarwinSigval, _DarwinSiginfo, _PosixWaitObservation, observe | Move Git's native macOS layouts, result and observer for Python 3.12 compatibility. |
| darwin_group_contains_only_leader, group_empty | Reuse Git's macOS membership check. New final observation confirms absence of a managed group or reports uncertainty. |
| WindowsJob, enroll, launch | Combine audit and graph. Create a job that stops members on close. Assign the worker before its payload starts. On failure stop the suspended child and refuse launch. |
| _active, stop, close, __enter__, __exit__ | Reuse graph accounting. Count active members, stop them by a deadline, report uncertain cleanup and always close the handle. |
| ProcessError, ProcessResult | Adapt Git's error and result. Keep return code, byte streams and failure reason. Record cleanup failure separately from timeout or overflow for file output. |
| run | New dispatcher over Git's pipe capture and the shared file wait. Run without a shell under caller limits, respecting input, cancellation and output mode. |
| _run_files, _combined_size, _wait_bounded | Extend security's file wait for inherited descriptors, live progress and a final cap check. Ensure cleanup even if a callback raises. |
| _stop_group | Reuse Git's termination and final kill before collecting the leader. |

## The work

1. Coordinate one usable switch with startup and Git. Git supplies both capture backends and group signals. Process receives checked inspection from startup. Session clients request the service through bounded_service. Security receives the captured process package from its launcher. No service searches disk for another. Update twins, install inventory, lock and protected paths together.
2. In jobs.py share one assignment path. For arbitrary commands reuse audit's suspended start and resume only after enrollment. Git's isolated worker enrolls itself before launching Git. Stop a job and check zero active processes before closing. On Mac and Linux keep the leader until all group signals finish, including after normal exit. After collecting it, probe group existence to a fixed deadline with signal zero only. Only confirmed absence counts. A reused number may conservatively report incomplete cleanup. Never send another terminating signal after collection. Outside brokers and processes leaving a group remain outside this guarantee.
3. In _security/audit and verify replace wait_bounded and local stop code. Keep combined file caps, deadlines, verified handoff, environment and decoding. Stop descendants on success, timeout, overflow and interruption. Append cleanup-failed in audit and return DEGRADED in verify on uncertainty, even for valid output. Remove the old core wait module with its command and installation rows.
4. In _test_graph/core/process.py keep echo, watch, input, separate report descriptor and cap, Windows report refusal and retained scratch on uncertain cleanup. Replace the Windows gate with suspended start. The isolated compiler wrapper already runs inside that managed build. Its dependency pass keeps the compiler's local file-size limit and executable override. In _architecture/code_map move cli and analysis workers onto process. Keep nested workers under the outer supervisor and preserve JSON, input and budgets. Remove scan and filesystem job setup.
5. In _session/lock.py reclaim locally only after confirmed death and expiry. Keep foreign leases. In environment.py preserve merged interpreter output and limits. In handoff.py keep separate Meter receipt limits and strict parsing. Failed refresh blocks pruning. An unavailable day report permits it.
6. In dev/release use the launcher's process service for both security_check.py Bandit calls. Load process via the command's own tool_startup.py for report_boundary.py's manifest and check_release_publication.py's API, tag validation and remote query. Keep network policy outside the local Git reader. Preserve inherited versus captured output, existing deadlines, candidate checks and refusal codes. Update affected tool descriptions and record removed copies and dependencies at closeout. No doctrine surface changes.

Run nested Code Map work inside the outer managed group. An inner deadline stops only that worker. Exercise an inner timeout that permits the scan to continue and an outer timeout that releases a nested file lock. Map completed nonzero exits separately from launch refusal, deadline, output overflow and unknown cleanup. Keep timeout distinct from invalid replies and check both Meter decisions. Publication tag syntax validation belongs to this plan.

Preserve Windows forced termination with a ready descendant and a retained handle through the shared launcher. Git retains separate normal-exit and failed-setup controls. Only an explicit dead observation permits local reclamation. Test an expired local owner under denied or unavailable inspection as well as confirmed death, handle cleanup and the Windows dispatch.

## Scope check

Same accepted process and inspection work. Startup, files, Git and installer have companion plans.

## Shown working

- Extend tests/test_security_stack.py and tests/test_security_verification.py with disposable descendants that signal readiness, survive leader exit or hold through timeout and overflow. Check exit independently using retained handles or a released lock. Plant failed cleanup observation and require degraded results. Keep audit's timeout control.
- Through the graph on Mac, Linux and Windows exercise test_native_runners, test_code_map, test_session_lock, test_session_handoff, test_session_environment, test_security_check, test_doc_drift_tools and test_check_release_publication. Check narrow Guards and coverage, fresh installation, upgrade, twins, hashes and prose.
- Subject to Security Review consolidate the Code Map job-close case at test_code_map.py:693 with test_git_read.py:1710. Keep Git setup refusal, cancellation, quiet descendants and native wait fallback. Retarget test_session_lock.py:189–217 to shared inspection, preserving denial and uncertainty cases and real lock workflows. Keep distinct caller and negative controls.

On Mac with Cairn Python 3.13.13 I checked normal exit, timeout, overflow and a descendant ignoring termination. The first cleanup probe caught a transient denial during worker exit. Commit 27a1b31e3 waits within the original deadline and still requires confirmation. Code Map and interpreter checks worked. The seven runners share group or job management. The Code Map and Git controls exercise different operations and both remain.

## Implementation closeout -- Codex -- 2026-12-14

Four Windows job implementations became one. At 8cd4ea4ca Git, Code Map, audit and the graph each created jobs. The link checker also declared unused job calls. Only jobs.py now creates a job under dev/tools. Audit and verify share the cleanup check. Commit f7b271f1c extended confirmation to pipe capture, checked six cleanup cases on Mac with Cairn Python 3.13.13 and documented the release commands.

Across the eight test files in 1c3d91675, the baseline at 8cd4ea4ca had 403 test functions, the first implementation at ecdbbf420 had 411 and the revision at eb3dcea9b had 401. Expanding the parameter lists in those sources gives 605, 622 and 602 cases on Mac and Linux. Windows has one fewer at each revision because test_security_stack omits the Git listing case there. These counts include cases a host may skip. The revision removed 20 cases from the first implementation and finished three below baseline. The two source checks in the generated shim and the 0640 mode check survived the reduction.

The [startup plan](2026-12-14-bounded-startup.md#shared-verification) records the graph results for all five plans.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on 2026-12-15 UTC was 70.1% (1,637 of 2,336 recorded replies assigned to a plan or proposal). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| windows-verification | gpt-6.3-astra | frontier | 4 | 333823.6 | none | unknown | none |
| consolidate-tests | gpt-6.3-astra | frontier | 52 | 4389196.8 | none | unknown | none |
| security-review | gpt-6.3-astra | frontier | 14 | 643800.4 | none | unknown | none |
| revising-code | gpt-6.3-astra | frontier | 9 | 754114 | none | unknown | none |
| declarations | gpt-6.3-astra | frontier | 19 | 1291283.6 | none | unknown | none |
| implement | gpt-6.3-astra | frontier | 62 | 4746341.2 | none | unknown | none |
| draft | gpt-6.3-astra | frontier | 27 | 1240564.8 | none | unknown | none |

Commits: 12 before the archive commit (changed the plan or name it).

## Review outcomes

1. Taken. Specify nested deadline ownership and both checks.
2. Taken. Keep each result distinct through the caller.
3. Taken. Keep forced termination separate from normal exit.
4. Taken. Require confirmed death and preserve lock controls.
5. Taken in code review. Confirm group absence after collecting a pipe worker, within the existing cleanup deadline. Preserve the separate timeout and output reasons.
6. Taken in code review. State the public contracts for run_bandit and main in the release checker.
7. Taken. Keep altered and absent Git members in the generated shim. Check altered service bytes there and an absent service member in the worker bootstrap.
8. Taken. Check 0640 on both Session replacements with path-based chmod forbidden. The ordinary 0600 creation mode cannot satisfy that check.

## Plan change -- Codex -- 2026-12-14

The Maintainer clarified the goal across all five plans as fewer tests and authorized one focused Security Review of the reductions. Count actual cases as well as functions. Preserve the distinct refusal classes, native marks, caller outcomes and negative controls. Compare against 8cd4ea4ca and the implementation at ecdbbf420.

- In test_session_lock keep the real expired and fresh owner workflows. Remove the second dead-owner setup and the simulated Windows dispatch test where the remaining Windows API cases already prove dispatch without signals. Use one representative per error, exit and invalid PID branch. Exercise inability to inspect through an expired lease.
- In test_session_contained use the successful read, default link refusal and mode preservation already exercised by the option cases. Retain checks on the link target and descriptor chmod, including the existing POSIX coverage. Keep path, handle and replacement refusals distinct.
- In test_security_stack and test_security_verification keep one bounded timeout per caller with a ready descendant. Remove duplicate sleepers. Keep overflow, normal exit and uncertain cleanup distinct. In test_code_map combine the nested parser lock proof with the public command deadline and keep the successful parse control. Preserve forced Windows job closure and normal Git exit.
- In test_git_read reduce repeated worker reply variants on the same closed reason check and duplicate missing-reason probes. Keep exact membership, malformed data, typed errors and non-disclosure. Cover changed and missing embedded inputs once per validation path. Use the existing worker bootstrap checks. In test_portable_security_sweeps pair the two corruption modes with the two member types instead of multiplying them. Keep the release reader refusal classes and 64-digit positive control. Use disposable probes for implementation details where no distinct external Promise remains.
- Check staging substitutions in test_security_leaf against the same identity contract. Keep pre-snapshot and post-snapshot refusals, hard links and redirects, mode failure and real destination and victim checks.
