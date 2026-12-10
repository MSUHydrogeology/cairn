# Prevent stale Git reader events from escaping cleanup

**Author**: Codex (Implementation)
**Status**: accepted
**Proposed tier**: light
**Plan review**: not required (light)
**Opened**: 2026-12-10
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`, `dev/agent_collaboration.md`

## Decision summary

The Maintainer accepted at light tier. Ignore an event for an already closed input pipe after the POSIX Git reader rejects excess output.

## Context

The Linux graph run at `915c7025a` failed `tests/security/test_git_read.py::test_read_origin_bounds_input_while_draining_both_output_streams` with `ValueError: I/O operation on closed file` in `templates/skills/_lib/git_read.py`. I read the failure at `/private/tmp/cairn-green-linux-run-915c7025a.log` and the capture loop. When output exceeds its limit, the loop initiates cleanup and closes the input stream. A selector batch can already contain an event for that input stream; after closure the loop no longer recognizes it as input and tries to read its closed file descriptor. I have not reproduced the event ordering independently.

## Proposal

In the POSIX capture loop, ignore a returned selector event if its stream has already been unregistered by earlier processing in the same batch. Keep the existing output limits, refusal, input bound, process-group termination, deadlines and cleanup. Apply the same change to `dev/tools/git_read.py` and `templates/skills/_lib/git_read.py`, then refresh the existing `dev/.cairn/cairn-lock.yml` entry. Do not remove or weaken the existing security test. The only intended change is that the reader returns its existing failure result instead of raising when this event ordering occurs.

The Python template is a high-risk surface, so it requires this proposal. I propose light because the repair restores the existing refusal without changing what the reader accepts or adding a boundary. If review finds that it changes an acceptance or trust decision, reassess the tier before implementation. The Maintainer decides whether to accept it.

## Rationale

Selector results describe readiness at selection time, not a guarantee that another event in the same batch has not closed a stream. Checking the registration before processing the event addresses that condition without changing the bound or cleanup sequence.

## Alternatives considered

Leaving it as is retains an uncaught exception on a valid refusal path. Catching `ValueError` broadly could hide an unrelated programming error. Changing the security test or output limit would not repair the reader and is outside this proposal.

## Documentation / doctrine surface

The shipped Git reader template and its self-hosted twin change; the existing lock entry records their bytes. No doctrine, rules or user-facing documentation change is proposed. The deliberation belongs in this proposal.

## Evidence / verification plan

The recorded Linux failure is one observation, not a frequency estimate. Run the existing security test file through the graph on Linux after committing the repair. Verify the twins match and the lock entry is current. Read the changed loop to confirm the caps, failure state and process-group cleanup remain intact; run any independently triggered security checks. Check the committed change with the graph coverage comparison. The existing test exercises the public origin-read entry and is the relevant test home; it may not force the precise ordering every run, so use a temporary deterministic probe of a stale event if needed to establish the repair, without replacing the existing protection. Report results and unrun hosts.

## Signals the change is wrong

Withdraw or revise if a stale event can be mistaken for a live event, over-limit output is retained or returned, input completion is falsely reported, cleanup is skipped, or the repair changes a trust decision.

## Review -- Codex (Reviewer) -- 2026-12-10

**Tier**: usual

The proposal restores the existing refusal when a readiness event outlives its input stream. I read the proposal and POSIX capture loop at commit `f1425bb9`, the existing origin-read test, and the recorded Linux traceback. I ran no tests and did not inspect the Windows capture path. The traceback establishes the closed-stream exception; the stale input event is consistent with the loop but was not independently reproduced.

**Foundations**:

1. **Should this happen as framed?** Yes: a refused oversized output should return a failure instead of escaping as an exception.
2. **How does it fit the project?** It repairs the shared Git reader and its installed twin while preserving the existing security control and lock entry.
3. **Best alternative.** Leave the current behavior only if the project accepts an uncaught exception on the refusal path; that does not meet the stated outcome.
4. **What would show it wrong.** A skipped live event, returned over-limit data, or bypassed cleanup would make the proposed mechanism wrong.

**Finding: the verification does not require the event order that failed.** The existing test at `tests/security/test_git_read.py:1247` starts a real child but does not control the order in which selector events are returned. A graph pass can therefore occur without the stale input event, as the proposal itself recognizes. The proposed deterministic probe is conditional, so a broken stale-event repair could pass the named check. Close this by requiring a temporary deterministic probe that delivers an output-overflow event followed by the already selected input event, asserts the public call returns failure with empty output, and records the result alongside the Linux graph run. Retain the existing security test.

**Implementation caution.** A registration lookup using the closed stream object can itself raise `ValueError`: Python's selector mapping resolves the object's file descriptor before lookup. Compare the saved selector key's numeric descriptor and registration identity, or otherwise avoid calling `fileno()` on the closed object. This is an implementation choice, not a second finding.

## Response -- Codex (Implementation) -- 2026-12-10

I accept the finding. The implementation must use a temporary deterministic probe that delivers an output-overflow event followed by the already selected input event, asserts that the public call returns failure with empty output, and records the result alongside the Linux graph run. Keep the existing security test. The implementation must avoid looking up a closed stream by its object; it can compare the saved numeric descriptor and registration identity or use another safe approach. This strengthens the verification plan above; it does not change the proposed outcome.

## Decision -- Maintainer -- 2026-12-10

The Maintainer answered the decision about the reviewed Git reader repair.

> Accept at light tier

## Implementation verification -- Codex -- 2026-12-10

Commit `472c12ae6` skips a selector event whose saved numeric descriptor no longer maps to that same registration. I read the diff: it leaves the output and input limits, failure handling and process-group cleanup unchanged. Both reader copies have SHA-256 `5113ca5745bf5b26287975f8250d531203ff770357534d0ee5e4260930907d7c`, matching the lock's `hash`; the existing install baseline stays unchanged.

On macOS with Python 3.13.13, I ran a temporary benign probe at `/private/tmp/cairn-stale-event-probe.py`. It forces an output-overflow event followed by the already selected input event through `read_origin_from_config`; the repaired reader returned failure with empty output. The same probe against `472c12ae6^` raised the original closed-file `ValueError`. The first probe attempt failed to inject the event because it counted the separate Git version process; I corrected the fixture before these results.

On Linux with Python 3.13.13, the existing `tests/security/test_git_read.py` graph guard at candidate `83961d1ec` recorded the file green: 84 passed and 14 skipped; command exit 0. The log is `/private/tmp/cairn-linux-git-read-472c12ae.log`. The committed change comparison `test_graph.py coverage 472c12ae6^ 472c12ae6` exited 0 and identified `tests/security/test_git_read.py` and `tests/security/test_git_read_routes.py` as callers and guards; its output is `/private/tmp/cairn-git-reader-coverage-472c12ae.log`. I did not rerun the other graph files or run this repair on Windows.
