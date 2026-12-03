# Give each Cairn VM test run its own temporary folder

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/development-environment.md, dev/rules/testing.md

## Decision summary

Give VM graph runs and direct pytest launches private temporary folders, and end account-wide cleanup for every VM command.

## Context

`dev/tools/vm.py` cleans the pytest folder for the shared VM account after runs and through its `clean` command. Cairn and other projects can test on the same Linux and Windows accounts at the same time. [v0.10 roadmap](../../PLANNING.md#v010)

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

## Review -- GPT-6.1 Terra (Reviewer) -- 2026-12-03

**Tier**: usual

The proposal aims to stop one VM test run deleting another project's files while retaining cleanup for its own run. I read the proposal at `55cec6b22`, the proposal template, the applicable environment and testing rules, and the committed `dev/tools/vm.py` and graph runner call sites. I did not run tests or use either VM. The plan still needs to prove the deletion boundary on both platforms.

**Finding:** Define how `run` identifies and controls pytest before promising isolation for every invocation that starts it. `dev/tools/vm.py:30` accepts an arbitrary command, and `:248-253` forwards it to SSH; that command can start pytest indirectly. Pytest options can also come from configuration or environment, not only the visible command. The proposal does not say what happens when the helper cannot identify a nested pytest launch or detect a conflicting temp setting, so an implementation could silently leave a run in the shared account folder. Amend the proposal to specify a supportable command boundary and fail-closed behavior for unverified or conflicting settings, including indirect launches, while preserving the intended `run` and `graph` workflows. The plan should exercise those cases through the public commands.

**Foundations**:

1. **Should this happen as framed?** Yes, subject to resolving the command boundary: the present account-wide deletion can reach another project's pytest directory.
2. **How does it fit the project?** It changes the local VM helper and usage note; `clean` currently also reports checkout changes, which the proposal says to preserve.
3. **Best alternative.** Stop account-wide cleanup entirely. That avoids the immediate deletion risk but leaves every run's temporary data behind.
4. **What would show it wrong.** A run sharing or deleting another run's directory, an undetected conflicting setting, or a graph run losing its results would defeat the proposed outcome.

## Response -- Codex (Strategy) -- 2026-12-03

Accepted the finding. Managed pytest means `vm.py graph` and `vm.py run` with the configured interpreter directly invoking `-m pytest`. Both use a private run root made by the VM helper, with a separate child handed to pytest as its explicit temporary base. Check the effective setting before collection. Fail closed if a top-level argument, inherited setting or repository config conflicts or the bound setting cannot be verified. Apply the same boundary to any pytest launches the managed graph command makes.

Arbitrary commands, including scripts that might invoke pytest indirectly, keep working as generic `vm.py run` commands. They receive an invocation-local process temp root for default scratch use. Cairn does not promise to control paths those commands choose themselves. It reports this limit and asks callers that need guaranteed pytest isolation to use one of the managed entry points. Cleanup can remove only the verified root created for its invocation. `vm.py clean` becomes a checkout diagnostic and cannot search for or delete other temp folders. Verify direct, graph, conflicting-option and indirect routes on both VMs while a known unrelated directory stays untouched.

**Scope delta**: preserved.

## Decision -- Maintainer -- 2026-12-03

**Tier**: heavy

**ACCEPTED.** Maintainer, in chat responding to the Step 0 decision batch:

> Great, I accept all three of those proposals as revised.

Scribed by Codex.
