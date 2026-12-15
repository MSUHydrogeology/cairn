# Plan: Batch release checkout verification

**Source proposal**: dev/proposals/archive/2026-12-15-codex-batch-release-checks.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: plan usual 101453232 (GPT-6.2 Sol, 2026-12-15), plan security 7601d70bf (GPT-6.3 Astra, 2026-12-15)
**Rules that apply**: [Safety Rule 12](../../../install/SAFETY.md#rule-12--git-owns-gits-facts-cairn-owns-policy), [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md), [Verification](../../agent_collaboration.md#verification)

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

1. **Initial verification.** In each process validate the complete inventory first. Use one private temporary directory outside the checkout. Write the observed bytes, including the link target for a symlink, to exclusive, numbered regular files. Reject a short write or a creation, flush, or close failure. Close each copy successfully before adding its name to the list. Use generated absolute paths safe for Git's line input. Refuse ambiguous paths. Keep temporary files only for the comparison. Report filesystem and Git failures as checkout refusals.
2. **Git comparison.** Before setting `_READER`, use `_git_bytes_at` with `hash-object --no-filters --stdin-paths`, with no write flag. Use `_repository_object_format` once for the required ID width. Require one exact ID per path in tree order. Reject missing, surplus, malformed, or wrong output. Keep path and revision for a mismatch. Retain only the head, listing, and SHA-256 digests of the actual bytes read. Never implement Git hashing in Python.
3. **Rechecks.** Pass that reference explicitly through the parent into `_detached_checkout` and its final check. Verify the original checkout twice and the detached checkout twice in the parent. The child establishes its own reference before binding its reader and checks again after Bandit. Every comparison reads the current tree listing, paths, modes, links, and bytes. Require identical commit, listing, and digests. Keep the checked reader's existing limits and operations. Neither process saves or imports a reference. The first parent and child reads use the existing initial route, which captures output in memory. The expected output is one line per object. Later comparisons use the checked reader for the listing, capped at 256 MiB.

## Scope check

Only the release checker changes. No changes to doctrine, shared readers, policy, scanner inputs, release order, or graph behavior. Private scratch assumes the same trusted user as the detached checkout. The existing refusal of external links and changes between observations stays in force. No claim about an edit reversed between reads. The Maintainer accepted the heavy tier and asked to proceed through the cut checks. An attended decision on the exact commit is still required before local master can move.

## Shown working

Use a disposable repository to exercise initial and later comparisons, including SHA-1 and SHA-256 where available, changed bytes, a changed link, a mode change, an extra file, a missing file, unusual names, a failed Git call, and malformed, short, reordered, and surplus output. Run `--bandit` with a tracked file changed under `assume-unchanged`. Confirm preflight passes and the first comparison names the path and commit before reader startup. Pair a clean child run with one changing bytes during the scan and observe its final refusal. Trace the reference through all four parent checks and both child checks. Keep existing controls. Run `test_graph.py select` and `coverage` before choosing any development files. Keep `tests/release/test_security_check.py` at its release trigger. Check claims, links, snippets, and the diff. Time the full bound command in a clean clone. After archive repeat cut Step 3 against the candidate, including the independent sweep. Do not wait on merge approval to close the plan.

### Evidence at 81d1e6384

- On Mac with Cairn Python 3.13.13 I ran the public checker in a clean detached clone. I used `git update-index --assume-unchanged README.md` and changed one byte. Preflight passed. Calling `main(["--bandit", head])` returned 1 naming the path and commit before the reader loaded. I restored the file and flag. The real clean command returned 0 in 12.8 seconds over 219 files. A forwarding wrapper observed the original reference on both detached checks and the final original check.
- I called the bound child entry twice with a stand-in for Bandit returning success. The unchanged case passed. Changing README.md during the scan produced the expected path and commit refusal at the child's second check. I also read the child's two calls to confirm they share its own initial result.
- Disposable SHA-1 and SHA-256 repositories accepted binary content, a newline in a name, and an internal link. Both reads rejected byte, mode, and link changes, an external link, and missing and extra leaves. The initial check refused creation, short write, and close failures before hashing, and seven failed or malformed Git replies.
- `test_graph.py select 5723c5187 81d1e6384` selected only `tests/test_scaffold_loader_checks.py`. The graph recorded 12 passes. Coverage over the same range also named the release file, with no missing promise or incomplete comparison for this change. The release file stays at Step 5. I did not run other platforms. Step 3 uses the Mac.

## Review outcomes

- Ordinary 1 taken. Shown working pairs a late change with a clean control and traces the references.
- Ordinary 2 taken. Step 1 requires successful close before listing each file.
- Security 1 taken. Shown working distinguishes the initial byte comparison from preflight. Step 2 uses the existing object format reader.

## Implementation closeout -- Codex -- 2026-12-15

The full Bandit command now completes with all six comparisons. The independent code review in `4fb6c555b` required no revision and remains below. No plan work remains. The candidate security scans and release graph checks belong to cut Steps 3 and 5.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Project attribution on 2026-12-15 UTC was 66.6% (5,187 of 7,789 recorded replies assigned to a plan or proposal). Step costs can include estimates for delegated replies. Test time comes from recorded runs.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | gpt-6.3-astra | frontier | 1 | 48670.4 | none | unknown | none |
| ready-to-archive | gpt-6.3-astra | frontier | 1 | 48366.4 | none | unknown | none |
| code-review | gpt-6.2-sol | high | 10 | 75324.5 | none | unknown | none |
| awaiting-code-review | gpt-6.3-astra | frontier | 12 | 605792.8 | none | unknown | none |
| awaiting-code-review | gpt-6.2-sol | high | 5 | 44247.4 | none | unknown | none |
| implementing | gpt-6.3-astra | frontier | 34 | 1557562.8 | 30.1 s | unknown | 1 |
| revising-plan | gpt-6.3-astra | frontier | 3 | 140161.2 | none | unknown | none |
| awaiting-plan-review | gpt-6.3-astra | frontier | 25 | 2818872.4 | none | unknown | none |
| plan-security-review | gpt-6.3-astra | frontier | 11 | 394770.4 | none | unknown | none |
| plan-review | gpt-6.2-sol | high | 10 | 61746.9 | none | unknown | none |
| awaiting-plan-review | gpt-6.2-sol | high | 6 | 60222.7 | none | unknown | none |
| drafting | gpt-6.3-astra | frontier | 4 | 478222.4 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-15-codex-batch-release-checks.md&#58; accepted | gpt-6.3-astra | frontier | 1 | 104126.4 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-15-codex-batch-release-checks.md&#58; revising | gpt-6.3-astra | frontier | 5 | 561860.4 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-15-codex-batch-release-checks.md&#58; awaiting-review | gpt-6.3-astra | frontier | 18 | 1869300.8 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-15-codex-batch-release-checks.md&#58; awaiting-review | gpt-6.2-sol | high | 11 | 84101.9 | none | unknown | none |
| dev&#47;proposals&#47;2026-12-15-codex-batch-release-checks.md&#58; drafting | gpt-6.3-astra | frontier | 2 | 247945.2 | none | unknown | none |

Commits: 10 before the archive commit (changed the plan or name it).

## Code review — GPT-6.2 Sol — 2026-12-15

I reviewed the implementation at `81d1e6384` and the verification record at `652442ba4`. I found no actionable discrepancy with the accepted plan.

I traced `main` through the two Bandit entry points. It clears the checked reader at dispatch and restores it on return. The parent binds its first read before setting the reader and passes that reference to both detached checks and the last original check. The child binds its own first read and compares against it after the scan. Each comparison inventories the checkout and rereads the files and link targets. The Windows index check and the portable sweep's calls to `_blob_oid_at` still have their old triggers.

I looked for changes that would let a different checkout pass. Inventory and mode comparisons still precede acceptance. For the first read, each scratch copy closes before its name enters Git's input. A nonzero return, a wrong line count, a missing final newline, and an unequal ID all refuse the check. Later reads compare their digests to those of the same bytes sent for the initial comparison. In a disposable directory I verified that Git's batch command returned the same object ID as its single-blob command for binary bytes at an absolute path containing a space, a quote, and a backslash.

The plan's recorded public and child probes cover the initial and late refusal paths. The graph record identifies the development check that ran and leaves the release test at its existing trigger. I ran no permanent test file. I did not independently measure the full bound command or exercise Windows. These checks observe bytes at specific read times. An edit reversed between reads remains outside their coverage.
