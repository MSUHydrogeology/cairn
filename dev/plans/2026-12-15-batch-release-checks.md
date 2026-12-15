# Plan: Batch release checkout verification

**Source proposal**: dev/proposals/archive/2026-12-15-codex-batch-release-checks.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: none yet
**Rules that apply**: [Safety Rule 12](../../install/SAFETY.md#rule-12--git-owns-gits-facts-cairn-owns-policy), [Protected surfaces](../rules/protected-surfaces.md), [Testing](../rules/testing.md), [Verification](../agent_collaboration.md#verification)

## Build summary

Give Git one file list per process and check every fresh read against the same verified content.

## What exists

In `dev/release/security_check.py`, reuse the existing tree listing, Windows index check, path inventory, mode and link checks, initial Git subprocess, and checked reader. Keep `_blob_oid_at` for the portable sweep. `_read_committed_payloads` already builds the detached checkout, but its response headers alone do not prove the payloads have the advertised IDs. Keep the structural Git check before creating that checkout.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `_checkout_bytes` | Extract the existing per-path mode, containment, and byte checks so initial and subsequent reads use one implementation. |
| `_verify_initial_blobs` | New helper to hash the observed bytes in one native Git call over private numbered copies and return fingerprints only on complete agreement. |
| `_verify_committed_checkout` | Extend this existing check to establish or compare a process-local reference for the specified commit. |

## The work

1. **Initial verification.** In each process validate the complete inventory first. Use one private temporary directory outside the checkout. Write the observed bytes, including the link target for a symlink, to exclusive, numbered regular files. Reject a short write. Use generated absolute paths safe for Git's line input. Refuse ambiguous paths. Keep temporary files only for the comparison. Report filesystem and Git failures as checkout refusals.
2. **Git comparison.** Before setting `_READER`, use `_git_bytes_at` with `hash-object --no-filters --stdin-paths`, with no write flag. Use the repository's object format. Require one exact ID per path in tree order. Reject missing, surplus, malformed, or wrong output. Keep path and revision for a mismatch. Retain only the head, listing, and SHA-256 digests of the actual bytes read. Never implement Git hashing in Python.
3. **Rechecks.** Pass that reference explicitly through the parent into `_detached_checkout` and its final check. Verify the original checkout twice and the detached checkout twice in the parent. The child establishes its own reference before binding its reader and checks again after Bandit. Every comparison reads the current tree listing, paths, modes, links, and bytes. Require identical commit, listing, and digests. Keep the checked reader's existing limits and operations. Neither process saves or imports a reference. The first parent and child reads use the existing initial route, which captures output in memory. The expected output is one line per object. Later comparisons use the checked reader for the listing, capped at 256 MiB.

## Scope check

Only the release checker changes. No changes to doctrine, shared readers, policy, scanner inputs, release order, or graph behavior. Private scratch assumes the same trusted user as the detached checkout. The existing refusal of external links and changes between observations stays in force. No claim about an edit reversed between reads. The Maintainer accepted the heavy tier and asked to proceed through the cut checks. An attended decision on the exact commit is still required before local master can move.

## Shown working

Use a disposable repository to exercise initial and later comparisons, including SHA-1 and SHA-256 where available, changed bytes, a changed link, a mode change, an extra file, a missing file, unusual names, a failed Git call, and malformed, short, reordered, and surplus output. Check a bad input in the real public release route. Keep existing controls. Run `test_graph.py select` and `coverage` before choosing any development files. Keep `tests/release/test_security_check.py` at its release trigger. Check claims, links, snippets, and the diff. Time the full bound command in a clean clone. After archive repeat cut Step 3 against the candidate, including the independent sweep. Do not wait on merge approval to close the plan.

## Review outcomes

None yet.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown | unknown |

## Plan review — GPT-6.2 Sol — 2026-12-15

Reviewed `5723c5187`. The plan accounts for the six existing comparisons and leaves the portable sweep on its own Git hash path. A source search for `_blob_oid_at` found its existing checkout caller and both sweep uses. Two details need to be resolved in the plan before the implementation evidence can distinguish the intended behavior from a partial implementation.

1. **Show that the optimized rechecks still refuse changed bytes.** The shown working asks for a bad input through the public route but leaves the point of failure open. A bad file present from the start can fail preflight or the initial Git hash, even if a later digest check is wired to the wrong reference. In `dev/release/security_check.py`, the parent checks again after the child returns, and the child checks again after Bandit. A direct read should account for the same original parent reference reaching both detached checks and the final original check, plus the child's own reference reaching its final check. Name a disposable paired probe that changes bytes after a successful initial comparison, observes refusal at the intended later checkpoint, and succeeds with the same inputs when the change is omitted. Report which public checkpoint the probe actually reached.
2. **Finish writing the observed bytes before giving Git the names.** Step 1 requires exclusive files and rejects short writes. A buffered write may report the requested length before a flush or close fails. In the planned `_verify_initial_blobs`, close each copy successfully before adding it to the Git input. Treat creation, writing, and close failures as checkout refusals. This also avoids relying on whether Git can reopen an outstanding Python file handle.

I read the committed paths and did not run permanent tests or time the release route.

## Plan review — Internal Security Review — GPT-6.3 Astra — 2026-12-15

**Important. Show that initial verification stops a changed file before loading the reader.** In `dev/release/security_check.py` (lines 1060–1074), ordinary edits can stop at preflight. A refusal there tells us nothing about whether the new batch comparison protects reader startup. Checkout bytes can differ from the trusted commit even when Git reports a clean tree.

In a disposable repository I marked a tracked file with `git update-index --assume-unchanged sample` and changed four bytes to four different bytes. The status command from line 218 returned empty output. Git's `hash-object --no-filters --stdin-paths` on a private numbered copy returned an ID different from `git rev-parse HEAD:sample`. Use this case for the planned public `--bandit` probe. Record successful preflight, refusal naming the file and commit at the initial comparison, and the command and result. The clean run supplies the positive control. This establishes a different guarantee from detecting a change after startup.

**Foundations**

1. **Reuse.** At `5723c5187`, the existing `_repository_object_format` (line 279) can establish the required ID width once per initial batch. The listing parser alone (line 323) decodes IDs without validating their width.
2. **Coverage.** I traced all six calls. Keeping generated names on the initial Git route avoids widening `dev/tools/_git_read/reads.py` (lines 708–718). The portable sweep retains its separate hash check.
3. **Simpler approach.** A disposable probe suffices. The existing changed-leaf test at `tests/release/test_security_check.py:102` calls the verifier directly.

I ran the Git probe only. The implementation and release run remain unverified.
