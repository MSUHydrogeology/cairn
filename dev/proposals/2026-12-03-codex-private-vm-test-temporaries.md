# Give each Cairn VM test run its own temporary folder

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/development-environment.md, dev/rules/testing.md

## Decision summary

Give each VM test run a private pytest temporary folder and let Cairn clean up only the folder it created.

## Context

`dev/tools/vm.py` cleans the pytest folder for the shared VM account after runs and through its `clean` command. Cairn and other projects can test on the same Linux and Windows accounts at the same time. [v0.10 roadmap](../PLANNING.md#v010)

## Proposal

Use a fresh regular directory outside the checkout for each `run` or `graph` invocation that starts pytest. Pass the directory to the child through pytest’s supported temp setting and keep its disposition local to that invocation. Refuse a conflicting explicit temp setting instead of assuming its ownership. Remove only the verified directory made by this invocation, on success or failure. If the command is interrupted and ownership cannot be confirmed, leave the directory in place and report its path. Make `clean` leave account-wide pytest folders and other projects’ files alone. Preserve the VM tool’s checkout and graph behavior.

## Rationale

Ownership is cheaper to check when creating the directory. Guessing which files in the shared account belong to Cairn causes cleanup to cross project boundaries.

## Alternatives considered

Disabling VM cleanup would avoid the immediate bug and leave orphaned folders. A persistent registry of all VM files is unnecessary for this run lifecycle.

## Documentation / doctrine surface

Change the local VM helper and its usage note. This crosses a deletion boundary on a shared account, so the plan should receive Security Review. No shipped installer change is involved.

## Evidence / verification plan

On Linux and Windows, simulate two invocations plus an unrelated sentinel directory. Verify distinct temp paths, cleanup on success and unsuccessful exit, and preservation of the sentinel, redirected paths and another invocation’s directory. Reuse the existing VM helper tests for command construction.

## Signals the change is wrong

Two runs share a temp location, cleanup reaches a neighbor, or a normal graph run loses its results.

## Scope delta

**Scope delta**: preserved.
