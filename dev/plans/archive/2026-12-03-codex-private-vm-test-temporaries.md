# Plan: Give each VM test run a private temporary folder

**Source proposal**: dev/proposals/archive/2026-12-03-codex-private-vm-test-temporaries.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/development-environment.md, dev/rules/testing.md

## Build summary

Give each VM test run its own temporary folder and provide a read-only check for the VM’s current work.

## What exists

The VM helper currently cleans account-wide pytest temp folders. The native graph runner prepares pytest arguments and owns receipt publication. Local VM access and interpreter choices live in the development-environment rules.

## The work

- After the graph result-retention work settles the runner path, change `dev/tools/vm.py` to allocate a private regular invocation root outside the checkout. Give generic commands an invocation-local process temp directory through the platform temp environment. Tell callers this covers default scratch only and direct them to the managed entry points for guaranteed pytest isolation.
- For a graph launch or the configured interpreter directly running `-m pytest`, use a child of the invocation root as the explicit pytest base. For the graph route, carry the base through `dev/tools/test_graph_run.py` into the existing `start_pytest` launch and use the pre-collection check in `dev/tools/test_graph_plugin.py`. Update their matching `templates/modules/default-on/` copies together. Reject conflicting command-line, inherited and config options before stripping or overriding them. Require the pre-collection check to verify the effective base in every managed launch. Refuse the launch if that check cannot run. Keep the runner's ordinary routes and evidence behavior.
- Remove account-wide cleanup from every command, including `clean`. Bind cleanup to the directory identity captured at allocation for the duration of deletion. Do not follow redirected roots, ancestors or descendants, including during permission recovery. Treat Windows junctions as redirects. Leave and report the directory when safe cleanup cannot be established.
- Add the Maintainer-requested read-only `vm.py check`. Print the VM checkout commit, a brief summary of its test processes, and the latest existing graph-run summary if available. Use counts or states and selected result fields. Report unavailable fields explicitly. Do not print raw process arguments, clean or start tests.
- Update the local development-environment rule and relevant tool promises. The VM command remains local. The shipped graph copies receive only the shared launch support. No installer changes.

## Scope check

Preserves the accepted proposal. Includes the separately requested read-only VM check from the v0.10 board.

## Shown working

On each VM use the direct, graph, conflicting-option and indirect routes beside an unrelated sentinel. Use the existing VM command-construction tests for argument, inherited and config conflicts, including a conflict that an override normally hides. A collection marker must show that setup did not run. Check distinct concurrent temp paths and cleanup after success and failure. Replace the run root and separately test a descendant symlink on Linux or junction on Windows. Confirm the sentinel's contents and permissions remain unchanged in each case. Check read-only reporting during an active test and with missing run data. Verify runner and plug-in parity and check that normal graph launch saves its scoped result.

### Windows diagnosis

The retired-module upgrade test passed in 54.74 seconds on Windows using Python 3.13.17, Git 2.56.0.windows.4 and the v0.9.1 code in a private checkout. The v0.7.0 installer's direct Git discovery check succeeded in 0.57 seconds. Another test process was present at the start and had exited by the end. We did not add artificial load on the shared VM. The historical message covers several discovery failures, so this run leaves the cause open. If it recurs, capture the historical Git command's outcome before changing the test or its timeout.

## Plan review -- Codex (Reviewer) -- 2026-12-03

The plan needs revision before implementation. I read the committed plan and accepted proposal, the applicable rules, `dev/tools/vm.py`, the graph runner and plugin, and `tests/test_vm_tool.py` at `7dd769625`. I searched for VM command construction and temporary-directory handling, using the existing `remote_command` and `_CLEAN` as positive matches. I did not run tests or use either VM.

**Finding 1:** The plan omits accepted behavior for generic `run` commands. The accepted proposal's Response gives these commands an invocation-local process temp root, reports the limit on controlling indirect pytest launches, and checks indirect and conflicting routes on both VMs. The plan's work covers only graph and direct configured-interpreter pytest launches, and its verification does not name those routes. `dev/tools/vm.py:248-253` currently forwards arbitrary commands. Add the generic-command behavior and both-platform checks to the plan, including inherited and repository-config conflicts and refusal before collection.

**Finding 2:** The graph integration and its shipped counterpart are not accounted for. The plan requires a change across the graph runner's override-scrubbing boundary, but names no implementation files and says the changes stay in local tooling. The tree also has `templates/modules/default-on/test_graph_run.py` and `templates/modules/default-on/test_graph_plugin.py`; the runner's plugin already checks launch arguments before collection. Identify the integration files and explain how the local VM-specific path preserves the installed graph tools' contract, or include their necessary changes and verification. Name the tests or temporary checks that exercise the public routes, as `dev/plans/_template.md` requires.

**Foundations**:

1. **What already exists?** `dev/tools/vm.py` constructs remote commands and handles Windows read-only cleanup; `tests/test_vm_tool.py` checks command construction. The graph plugin verifies launch arguments before collection.
2. **Is the arc complete?** No. Generic commands and the runner's installed counterpart need the treatment described above. The development-environment rule is the identified local doctrine surface.
3. **Is there a simpler set of changes?** Reuse the existing command construction and applicable cleanup handling, with an invocation-owned root; stopping cleanup alone would leave the accepted cleanup outcome unmet.

## Plan Security Review -- Codex (Security Review) -- 2026-12-03

Two boundaries need explicit acceptance checks before implementation. I read the plan, accepted proposal, applicable rules, VM helper and graph launch code at `58af9f585`. I did not connect to either VM or run tests.

1. **Important — cleanup must bind to the original directory throughout deletion.** The plan's ownership check could pass for a replacement directory owned by the same shared account. Also, lines 169–177 of `dev/tools/vm.py` currently change permissions on tree entries after checking only for symbolic links. On Windows a junction can redirect that permission change through a descendant even when the invocation root remains regular. Require proof of the original directory's identity and cleanup that cannot follow redirected roots, ancestors or descendants, including during permission recovery. If safe cleanup cannot be established, leave and report the path. Extend the existing native sentinel check to cover a replaced root and a descendant symlink on Linux or junction on Windows. The sentinel's contents and permissions must stay intact.
2. **Important — the effective pytest value alone cannot establish refusal of conflicts.** Lines 2036–2044 of `dev/tools/test_graph_run.py` specify that the runner strips inherited `PYTEST_ADDOPTS`. Pytest also accepts options from configuration and the command line. A final parsed `basetemp` equal to the injected value can therefore hide a conflicting earlier setting. Require the managed launches to reject conflicts before scrubbing or overriding those sources, and require the pre-collection check to run or the launch to fail closed. The existing conflict check should include one case where the conflicting value would otherwise be hidden and use a collection marker to prove pytest setup never ran.

The read-only check's selected fields and omission of raw process arguments fit the shared-account boundary. Reusing the existing command and graph launch paths keeps the change focused if the two conditions above are met.

## Code review -- Codex (Reviewer) -- 2026-12-04

The graph launch has a cleanup path that bypasses the invocation root's identity check. I read implementation `688b2a28`, the plan and its reviews, and the changed tests. I did not run tests or connect to either VM; the coordinator is running the native checks.

1. **Bind graph-child cleanup to the created directory.** `start_pytest` creates `pathTemp` inside the managed VM root but its `finally` calls `shutil.rmtree(pathTemp, ignore_errors=True)` by pathname before `vm.py` checks the invocation root. A test or overlapping process can rename that child and put a different real directory at the same name; the runner then removes the replacement even though the outer root retains its identity. This bypasses the plan's requirement to clean only owned directories and report unsafe cleanup. Apply an identity-bound cleanup to this child or leave it for the verified outer cleanup, and exercise replacement of the graph child with a sentinel. Evidence: `dev/tools/test_graph_run.py`, `start_pytest` and `dev/tools/vm.py`, `_remove_run_folder`.
2. **Record the named native checks.** The plan requires Linux and Windows checks for managed and indirect routes, conflicting options, concurrent runs, cleanup redirects, read-only reporting and shipped parity. No results are recorded for this implementation yet. Record the commands, interpreter, platform and outcomes, including any unrun cases, before closeout. Evidence: this plan's Shown working and commit `688b2a28`.

**Foundations**:

1. **What already exists?** The VM helper owns the invocation root; the graph plugin already checks launch arguments before collection, and the changed tests exercise direct commands and worker bases.
2. **Is the arc complete?** The local helper, shipped graph twins and usage rule are changed. The graph child cleanup and native evidence above remain open.
3. **Is there a simpler set of changes?** The outer invocation cleanup can own the graph child as well, provided it preserves the required identity and redirect checks. No separate persistent registry is needed.

## Closeout -- Codex -- 2026-12-04

The VM wrapper owns cleanup. Its graph runner leaves managed pytest scratch for the wrapper, and checks that the private Git checkout is still the one it created before removing it. The replacement regression leaves the substitute directory alone at the graph launch boundary.

The focused pytest selection in `tests/test_vm_tool.py` and `tests/test_test_graph_port.py` passed on Mac (20 cases) and natively on Linux and Windows (19 each) with Python 3.13. The two affected graph cases passed on all three hosts after the review correction. A temporary indirect pytest case passed on both VMs. Checks covered two overlapping scratch allocations, cleanup on success and failure, symlink and junction neighbors, a replaced root, conflicting settings before setup, two-worker graph recording, and read-only status with active tests, missing data and saved fields. Both installed graph files match their local copies.

## Plan costs

Saved Meter report age 2131 min. Overall coverage is unknown. Recent attribution recovery was partial. 7952 project replies have no plan assignment. No measured rows match this plan.

Agent turnaround sums the observed dispatches and shows their count. Timing uses the requested model. Meter usage comes from separate observations.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| code-review | gpt-6.1-terra | medium | unknown | unknown | unknown | 81.584 s (1 run) |

Commits: 9 before the archive commit (changed the plan or name it).
