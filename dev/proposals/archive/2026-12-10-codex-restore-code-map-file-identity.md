# Restore Code Map’s POSIX file identity check

**Author**: Codex (Strategy)
**Status**: rejected
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-10
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

## Decision summary

The Maintainer declined the proposed Code Map identity repair for v0.11. The guide records the current POSIX limitation; no future implementation is committed.

## Context

The v0.11 release source read found that Code Map records a file’s size when it inspects the name, then calls the shared reader, which starts with a fresh inspection. Before the shared-helper change, the reader compared the opened file’s device and inode with the first inspection. An inode is the filesystem’s number for a file. If a different regular file takes the name before the shared reader’s inspection, that reader can successfully read it while the report retains the earlier file’s size. The shared reader uses the open parent directory, refuses links, enforces the byte limit and checks stability during the read. The finding concerns the integrity of the report. [Step 6](../../plans/archive/2026-12-09-shared-helpers-group-3.md#the-work) · [POSIX inspection and read](../../tools/code_map.py#L500) · [Report assembly](../../tools/code_map.py#L1134)

## Proposal

Pass the inspection’s stat result from `_PosixFilesystem.read_file` to `read_regular_bytes` as an optional keyword. In `read_regular_bytes`, use `os.path.samestat` on the descriptor stat the helper already obtains before it reads any bytes. Compare device and inode, the same fields the original check compared. Raise `OSError` on mismatch so the collector marks the file incomplete with its existing `file-read-or-race` diagnostic and charges the existing failed-read budget. Callers that omit the keyword use the current defaults. Keep the shared opener and its checks, the anchored root walk, the byte limits and the Windows handle-based backend. [Shared reader](../../tools/_session/contained.py#L468) · [Existing refusal](../../tools/code_map.py#L1185)

Edit the Code Map and shared reader source pairs, including both shipped copies. Refresh the existing Code Map hash in Cairn’s lockfile, following Step 6. [Code Map](../../tools/code_map.py) · [Shipped Code Map](../../../templates/modules/team-gated/code_map.py) · [Shared reader](../../tools/_session/contained.py) · [Shipped shared reader](../../../templates/skills/_lib/_session/contained.py) · [Lockfile](../../.cairn/cairn-lock.yml)

## Rationale

This restores the published refusal of path races at the point that knows which file was opened, using the existing descriptor check and without another filesystem call. The heavy tier applies because the repair changes what two shipped Python templates accept at an existing filesystem boundary. [Traversal promise](../../../docs/code-map.md#traversal-boundary) · [Protected surfaces](../../rules/protected-surfaces.md) · [Review rules](../../agent_collaboration.md#review-rules)

## Alternatives considered

A name check immediately before calling the shared reader leaves a gap between that check and the open. Reinstating the old dedicated reader would duplicate the checks and byte limits consolidated in Step 6. Leaving the implementation as it is lets a scan report analysis for a different file than the one it inspected.

## Documentation / doctrine surface

Keep the design and verification record in `dev/`. The descriptive Code Map guide already promises the restored behavior. Record the optional argument at its source and keep each shipped copy byte-identical to its twin. [Documentation layers](../../DOCUMENTATION_PLAN.md) · [Code Map guide](../../../docs/code-map.md#traversal-boundary)

## Evidence / verification plan

I read the pre-Step-6 reader in the parent of `f8e1a94d5` and traced the current collector and shared reader at `eb70f47bd`. The evidence so far is from source. Runtime verification is pending.

- Use the existing collector test harness in a temporary check after the repair. Give the collector a stable, harmless Python source file. Supply the recorded identity from a second benign file of the same size while keeping the source path. Check that the collector reports incomplete analysis with `file-read-or-race` and emits no symbols for that source. This tests the mismatch with ordinary files, without changing a filesystem entry during the scan. Record the check and result in the plan and discard the temporary check. [Collector test harness](../../../tests/security/test_code_map.py#L529)
- Run the existing Code Map and shared-reader guards through the graph on a POSIX host. The Code Map file covers stable CLI output, installed parity, the linked root, byte limits and interrupted-read accounting. The shared-reader file covers ordinary reads, size limits and existing refusals. Compare both source pairs byte for byte and verify the updated lock hash. Preserve all existing guards and native marks. Refresh affected graph evidence and keep the independent release checks at their existing triggers. [Code Map guards](../../../tests/security/test_code_map.py) · [Shared-reader guards](../../../tests/test_session_contained.py) · [Release checks](../../release/RELEASE_PROCESS.md#241-checks-to-run)

## Signals the change is wrong

A mismatched identity yields analyzed symbols, a matching identity is refused, or an existing guard exposes a change to link refusal, read budgets, installed parity or native Windows behavior.

## Scope delta

**Scope delta**: preserved.

## Review -- Codex GPT-6.1 Terra -- 2026-12-10

**Tier**: usual

The proposal restores the link between the file Code Map inspected and the file it analyzes while retaining the shared reader. I found no actionable defect in the proposal. The Maintainer's implementation decision remains open.

**Foundations**

1. **Should this happen as framed?** Yes. The current POSIX collector records the first inspection's size, while the shared reader makes its own later inspection; the guide promises refusal of path races. The proposed identity comparison restores the earlier check before reading.
2. **How does it fit the project?** Group 3 step 6 consolidated the reader; the proposal extends that reader rather than reinstating a copy. It retains the existing bounds and Windows backend, and updates both shipped pairs and the Code Map lock row.
3. **Best alternative.** Keeping the current code avoids an option but leaves the first inspection unbound to the opened file. A separate reader would duplicate the checks group 3 consolidated.
4. **What would show it wrong.** A mismatch returning analyzed symbols, a matching file being refused, or a changed refusal or budget would contradict the proposed outcome. The named collector check and existing guards address those questions; their results are still pending.

**Tier assessment.** Heavy is appropriate: the proposal changes a shipped Python template's behavior at an existing filesystem input boundary. Its plan calls for the ordinary plan review and Security Review; the Maintainer sets the tier in the Decision.

**Coverage and limits.** I read this proposal at `314bc165e`, group 3's accepted step 6, the current POSIX collector and shared reader, the pre-group-3 reader, the traversal promise in `docs/code-map.md`, and the review rules. The old reader compared device and inode; the current shared reader checks its own inspection against the opened descriptor, but does not receive the collector's earlier identity. I ran no tests, swapped no files and did not reproduce the race. The proposal's temporary check, graph guards and independent release checks remain to be performed after authorization.

## Decision -- Maintainer -- 2026-12-10

**REJECTED for v0.11.** The Maintainer said, “I don't think anyone would care about that,” after the recommendation to defer the repair from v0.11, and “Gotcha” after the coordinator specified recording the limitation in the guide and this disposition. The guide describes the current behavior. This decision commits no future implementation.
