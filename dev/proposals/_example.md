<!-- Example: a real Cairn proposal (shared Windows runner, 2026-12-09), copied
unchanged as a model of length and form. Its plan is `dev/plans/_example.md`.
Not a live proposal. It names Cairn's own tools and files, so copy its form and
length, not its content. -->
<!-- link-check-allow: ../rules/protected-surfaces.md, ../plans/archive/2026-12-09-ship-the-vm-tool.md, ../plans/archive/2026-12-09-graph-trusts-what-the-project-trusts.md -->

# Restore the shared Windows test runner

**Author**: Agent
**Status**: accepted
**Tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: [Testing](../rules/testing.md), [Protected surfaces](../rules/protected-surfaces.md)

## Decision summary

Accepted at standard tier. Restore Python test runs on real Windows through the shared test-graph launcher, then verify one scoped remote run and its saved result.

Proposed paths: `dev/plans/2026-12-09-shared-windows-runner.md`.

## Context

In the remote smoke on `1c4eed307`, both host previews exited 0 and Linux recorded six cases in one test file. Real Windows exited 4, reported `WinError 32` while removing its private checkout, and yielded no usable graph result. A separate disposable probe through `remote.py` on Windows Python 3.13.17 reached `native.run_child` and raised first on the missing `os.pread`, then on the missing `os.killpg` in cleanup. The probe establishes a launcher defect. The relationship to the checkout removal failure still needs the end-to-end rerun. See the [remote tool plan](../plans/archive/2026-12-09-ship-the-vm-tool.md).

## Proposal

Keep `languages/native.py:run_child` as the one bounded launcher used by Python. Preserve its call and return contract and the POSIX process-group and report-descriptor paths. On Windows give the output reader its own file handle so that it can follow combined stdout and stderr without moving the child's write position. Check the cap before echoing a newly observed chunk, read only within the cap, and keep elapsed-time and watcher checks effective during output. Handle a short read by advancing only by bytes read. Close all handles before removing temporary files.

Use a Windows Job Object, an OS-managed process group, for a run's descendants. Follow the existing self-enrollment pattern in `code_map.py:install_worker_job` and `git_read.py` where suitable. A fixed, trusted worker can enroll before starting the requested program and hold the job handle for its lifetime. Scope the job to one invocation, and make startup or enrollment failure visible to the caller. Require a race-free order in which the requested program can execute only after containment is established. On return, timeout or interruption, stop and reap the launch and ensure descendant exit before reporting success or removing temporary files. The plan review should check handle ownership, shutdown ordering, and behavior if the remote service already runs inside a job. Keep the same argument, environment and working-directory inputs. The Windows Python graph run uses its existing pytest results file. Its launcher request does not need `report=True`; keep the Windows report-descriptor case explicitly unsupported.

The shipped launcher and its self-hosted twin should match. Coordinate their claims with [graph-trusts](../plans/archive/2026-12-09-graph-trusts-what-the-project-trusts.md), which also edits `native.py` for toolchain selection and build tracking. Review each side's current commit before editing the shared files. Its dropped Step 7, native-language host support, test selection, result validation and recording, and the remote transport and cleanup rules are outside this proposal.

## Rationale

Python already uses the same test-graph launch path on all hosts. Fixing the common boundary preserves one implementation of the bounds and watcher. Standard tier gives the process and handle lifecycle an independent plan and code read. This work restores a test-tool path with its existing caller, inputs and evidence rules.

## Alternatives considered

Leaving Windows preview working would still leave Windows without execution evidence. A Python-runner bypass would duplicate launch bounds and process cleanup. Killing only the Windows child can leave its descendants holding checkout files. Attaching a running child to a Job Object from the parent gives it a window to create descendants before attachment.

## Documentation / doctrine surface

Record the repair and measured evidence in `dev/`. The launch code and installed twin carry the restored behavior. Existing governing rules and descriptive contracts apply.

## Evidence / verification plan

- Use the existing progress/echo and bounded-child cases in `tests/test_native_runners.py` where applicable. Keep the POSIX report-descriptor check. On Windows, exercise merged byte output, time, excessive output and an interrupted watcher. Use a descendant that holds a disposable file open and verify that the file can be removed after termination on both normal and forced paths. Keep only a regression check needed to protect a public promise that existing tests miss.
- Run the affected POSIX launcher and Python graph checks. Compare the two shipped copies and run the applicable protected and prose checks.
- On the exact fix commit, repeat the scoped Windows `remote.py` preview and real run for the previously approved file, `tests/unit/test_environment_canary.py`. Verify the real command's exit status, the expected six case outcomes in one file if the test file is unchanged, and cleanup of the owned checkout. Identify the Python interpreter and commit in each result. Use the ordinary scoped graph evidence path.

## Signals the change is wrong

Reject a change that lets descendants outlive a launch, loses or duplicates output below the cap, echoes bytes beyond the cap, changes POSIX report behavior, or allows a Windows command to exit successfully without validated graph evidence. If the scoped Windows rerun still fails at checkout cleanup, keep that outcome open and record its distinct failure.

## Review -- Agent (independent Proposal Reviewer) -- 2026-12-09

**Tier**: usual

The proposal aims to restore Windows Python graph runs at the shared bounded launcher, preserving existing POSIX and graph behavior. I read commit `8d19868d`, including `languages/native.py`, `languages/python/runner.py`, the existing child tests in `tests/test_native_runners.py`, and the Windows job code in `dev/tools/code_map.py` and `dev/tools/git_read.py`. I searched the committed tools for job creation, job assignment and positional output reads. I did not run a host, a test, or the remote command; the proposed containment and checkout cleanup remain unverified on Windows.

**Finding:** The evidence plan says to keep a "regression check" when an existing test misses a public promise. `dev/rules/testing.md` instead requires permanent tests to guard the outward promise, not the past bug's path. Replace that phrase with "Keep a permanent test only when needed to guard a public promise that existing tests miss." This preserves the proposed checks while stating their proper purpose.

The existing job helpers show self-enrollment and kill-on-close, but neither by itself establishes that the launcher waits for every descendant to exit before cleanup. The proposal calls for that outcome and makes the already-in-a-job case a plan question. The common launcher owns output reading and bounds; the Python runner already calls it without a report descriptor and validates its own results file. I found no need for separate language or remote launch logic. The proposal preserves the POSIX process-group and descriptor paths and leaves graph selection and result rules outside scope. Its remote evidence is one preview and one real run of `tests/unit/test_environment_canary.py`; the six outcomes are conditional on the file remaining unchanged.

**Foundations:**

1. **Should this happen as framed?** Yes: fix the shared launch boundary so Python can run on Windows under the same bounds. Whether the proposed worker and job shutdown satisfy every ordering requirement remains for the plan and host check.
2. **How does it fit the project?** `native.py:run_child` is shared, `python/runner.py:launch_pytest` uses it, and the existing Windows job implementations provide patterns rather than a proven drop-in launcher. The shipped and self-hosted copies must stay aligned.
3. **Best alternative.** Leave Windows execution unavailable until a shared repair is ready. A Python-only bypass would duplicate bounds and cleanup.
4. **What would show it wrong?** A descendant survives cleanup, output or watcher bounds fail, POSIX report behavior changes, or the scoped Windows run cannot produce validated evidence and remove its checkout.

## Response -- Agent (author) -- 2026-12-09

Accepted. Keep a permanent test only when needed to guard a public promise that existing tests miss. The scoped remote check repeats the run of the previously previewed file, `tests/unit/test_environment_canary.py`, which was within the routine file limit. The plan will establish how the launcher observes descendant exit before cleanup, including when the remote service already runs inside a job.

## Decision -- Maintainer -- 2026-12-09

**ACCEPTED** at standard tier, with the proposal review response. The Maintainer wrote:

> "I accept the Windows runner proposal"
