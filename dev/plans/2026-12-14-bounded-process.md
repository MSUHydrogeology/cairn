# Plan: Share process supervision and confirm security cleanup

**Source proposal**: dev/proposals/archive/2026-12-14-claude-low-level-modules.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-14
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Conventions](../rules/conventions.md), [Testing](../rules/testing.md)

## Build summary

Give tools one way to run programs under limits and make audit and verify report when they cannot confirm that workers stopped.

## What exists

At 8cd4ea4ca I searched subprocess calls and job creation in dev/tools and dev/release. Git, Code Map, audit and the graph each build Windows jobs. Audit and verify share a wait that collects the child too early for safe group cleanup. Git observes exit while keeping the leader's process number reserved. Session checks individual lock holders. A dead leader says nothing about surviving group members.

Proposed paths:
- dev/tools/_bounded/inspection.py
- dev/tools/_bounded/process/__init__.py
- dev/tools/_bounded/process/jobs.py
- templates/skills/_lib/_bounded/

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

## Scope check

Same accepted process and inspection work. Startup, files, Git and installer have companion plans.

## Shown working

- Extend tests/test_security_stack.py and tests/test_security_verification.py with disposable descendants that signal readiness, survive leader exit or hold through timeout and overflow. Check exit independently using retained handles or a released lock. Plant failed cleanup observation and require degraded results. Keep audit's timeout control.
- Through the graph on Mac, Linux and Windows exercise test_native_runners, test_code_map, test_session_lock, test_session_handoff, test_session_environment, test_security_check, test_doc_drift_tools and test_check_release_publication. Check narrow Guards and coverage, fresh installation, upgrade, twins, hashes and prose.
- Subject to Security Review consolidate the Code Map job-close case at test_code_map.py:693 with test_git_read.py:1710. Keep Git setup refusal, cancellation, quiet descendants and native wait fallback. Retarget test_session_lock.py:189–217 to shared inspection, preserving denial and uncertainty cases and real lock workflows. Keep distinct caller and negative controls.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review -- Sol (Internal Plan Reviewer) -- 2026-12-14

1. Define who owns nested Code Map launches and timeouts. `_architecture/code_map/analysis.py:198,421` runs workers under the outer supervisor. A nested POSIX launch that creates a fresh session escapes outer cleanup. A nested launch in the outer group cannot terminate the whole group when one file times out. State the contract for both deadlines and exercise an inner timeout that leaves the scan alive and an outer timeout that releases a file lock held by nested work.

2. Declare how the shared result represents launch failure, deadline, output refusal, nonzero exit and uncertain cleanup. `analysis.py:210–215,426–442` already distinguishes deadline expiry from a reply that cannot be decoded. `_session/handoff.py:234,341` uses the outcomes of two different Meter calls for different pruning decisions. Check the distinctions through the callers so changing a backend result cannot silently alter caller behavior.

I read the relevant paths at `342e76332`. I did not run implementation or host checks.

## Plan review -- Astra (Internal Security Reviewer) -- 2026-12-14

1. **Preserve forced termination as well as normal exit.** At `342e76332`, [Code Map](../../tests/security/test_code_map.py#L743) kills the worker while its child is alive. [Git](../../tests/security/test_git_read.py#L1710) releases a waiting process and requires a successful reply. The new Code Map supervisor assigns a suspended process from outside. Git's worker enrolls itself. A missed assignment in the first path could leave a child running while the Git check passes. Retire the old Code Map setup only with equivalent native coverage through the shared launcher. Reuse the planned Windows timeout case with a ready, quiet descendant and a retained handle. Keep the separate normal Git exit and setup refusal controls.
2. **Check uncertainty through the lock caller.** [Lock reclamation](../tools/_session/lock.py#L181) currently negates a Boolean. Negating an unknown value such as `None` would permit reclaiming a live holder's expired lease. Require an explicit confirmed-dead result. In [the lock cases](../../tests/test_session_lock.py#L189), carry denial or unavailable inspection through an expired local lock and check the original owner remains. Retain the dead-holder control, handle cleanup and Windows dispatch without signaling.

**Foundations** I compared the accepted proposal with both job paths, lock inspection and [Git's POSIX cases](../../tests/security/test_git_read.py#L907). Group termination cannot settle individual lock ownership. Reuse the planned caller cases for the two checks. I ran no permanent tests or native workers.
