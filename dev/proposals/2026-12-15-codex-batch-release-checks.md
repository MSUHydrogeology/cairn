# Batch the release checkout comparisons

**Author**: Codex
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: none yet
**Rules that apply**: [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Security trigger](_template.md), [Cut Step 3](../release/RELEASE_PROCESS.md#23-step-3-review-shipped-instructions-and-run-security-scans)

## Decision summary

Keep all six checkout comparisons around Bandit and read the committed files together once per comparison. Reuse the Git reader in `dev/release/security_check.py` for v0.12. One comparison took under a second in a disposable trial on the Mac.

## Context

During the cut the Maintainer asked, “Yeah can git just be fed a list?” and then, “Kill it. Let’s fix it”. I stopped the release checks at `08c68cc4f`. The current comparison asks Git for the object format and the hash of each file. Across six passes over 1,870 files those two operations alone make 22,440 calls. The checked reader adds launch and validation work to each call.

## Proposal

In `_verify_committed_checkout`, keep listing the requested commit and comparing the full set of paths, including ignored extras. Use `_read_committed_payloads` with that listing. It already supplies the detached checkout through one `git cat-file --batch` call. Compare the local bytes of each file or the link target with the returned bytes for its path. Preserve the mode, type, containment, Windows index, and error checks. Read again at every existing checkpoint. Keep the Git reader limits and refuse incomplete responses.

Keep the independent Git object integrity check before building the detached checkout. A batch response identifies each object but does not independently hash its payload. Verify in plan review that corrupt or substituted objects cannot get the scanner to accept different bytes. Keep replacement references disabled and keep the independent hash checks for the portable sweep runner and policy. Leave the graph, portable sweep, and shared Git interface alone.

## Rationale

The existing batch reader handles arbitrary bytes and verifies the response order, identifiers, types, lengths, and end of stream. Reuse keeps path handling in one place. The cost is holding committed content during each comparison. The detached checkout already needs that same batch. The comparison must release it before launching the next operation.

## Alternatives considered

Keeping the loop would delay every cut. Reading the object format once would still launch Git per file. Feeding filenames to `git hash-object --stdin-paths --no-filters` was faster in the trial. It would require a new checked Git operation and separate handling for link targets and unusual path names.

## Documentation / doctrine surface

This is an internal change to the release checker. Update its comments. Keep release instructions, install files, and governance unchanged. The [documentation plan](../DOCUMENTATION_PLAN.md) puts this decision in the development record.

## Evidence / verification plan

On Mac with Python 3.13.13 and Git 2.53.0 in the clean cut clone, the current checked calls took 8.32 seconds for 24 evenly spaced paths. That projects to about 11 minutes for one checked pass. The existing checked batch read and local comparisons took 0.55 seconds for all 1,870 regular files (47,791,836 bytes). Shared setup took 0.23 seconds. The direct path-list trial took 0.11 seconds. These are single measurements. The tree had no symlinks.

Use the existing checkout cases in `tests/release/test_security_check.py` through the graph at their release trigger. Use disposable probes for altered bytes, extra paths, links, and invalid batch data. Time a complete checked pass on the same tree. Restart Step 3 on the new candidate, including the bound Bandit command and the separate cut sweep. Carry no interrupted result forward.

## Signals the change is wrong

A changed file or malformed response passes, a link is followed instead of compared, the scanner trusts a replacement object, a valid candidate exceeds an existing limit, or Git still launches per file.

## Scope delta

**Scope delta**: preserved. Keep the release checks and their order.

## Review -- GPT-6.2 Sol -- 2026-12-15

**Tier**: usual

The proposal targets the repeated Git launches while keeping six checks of the files Bandit can see. Reusing the materializer’s batch reader avoids introducing a second reader for arbitrary path and file bytes. I traced the six calls and the reader at `004b2d015`. I did not rerun the timing or release checks.

1. **Bind each comparison to the requested commit.** The first comparison runs before the sterile `fsck` in `_detached_checkout`. The later comparisons run after it and the batch reader validates the identifier in Git’s response header rather than independently verifying the payload. The proposal should give plan review an explicit equivalence criterion for all six checkpoints, including what binds the bytes returned after the integrity check. The criterion should apply to the parent and detached worktrees and preserve the independent sweep checks.
2. **Check both reader paths and the actual limits.** The first parent and child comparisons occur before their respective `_READER.set` calls. The current bootstrap subprocess reads all stdout into memory, while the checked reader has its own limits. The measured 47,791,836 bytes cover one candidate. Have the plan state which path supplies each read, what bounds it, and how a limit failure is reported. Time an actual candidate pass on the final route and verify that the checked reader accepts that candidate.

**Foundations**

1. **Should this happen as framed?** Batching fits the performance problem if the independent binding and failure behavior hold at every checkpoint.
2. **How does it fit the project?** It reuses the materializer’s reader within the release checker and leaves the portable sweep and its separate integrity checks in place.
3. **Best alternative.** Batch the existing disk-byte hashing where Git’s path handling permits, with an explicit route for symlinks and unusual names. It retains comparison against tree object IDs and costs more implementation work.
4. **What would show it wrong.** A comparison accepts bytes that do not belong to the requested commit, or the actual release route refuses the candidate because of batch size.
