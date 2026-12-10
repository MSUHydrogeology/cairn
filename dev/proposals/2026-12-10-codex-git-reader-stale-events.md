# Prevent stale Git reader events from escaping cleanup

**Author**: Codex (Implementation)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: not required (light)
**Opened**: 2026-12-10
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`, `dev/agent_collaboration.md`

## Decision summary

Prevent an already closed input stream's stale selector event from raising an exception after the POSIX Git reader rejects excess output.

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
