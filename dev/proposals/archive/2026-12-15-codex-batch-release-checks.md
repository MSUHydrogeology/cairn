# Batch the release checkout comparisons

**Author**: Codex
**Status**: accepted
**Tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-15
**Reviews**: proposal usual 984fdea27 (GPT-6.2 Sol, 2026-12-15)
**Rules that apply**: [Protected surfaces](../../rules/protected-surfaces.md), [Testing](../../rules/testing.md), [Security trigger](../_template.md), [Cut Step 3](../../release/RELEASE_PROCESS.md#23-step-3-review-shipped-instructions-and-run-security-scans)

## Decision summary

Keep all six checkout comparisons and give Git a list of files to hash in one call. Each process verifies the first read independently, then uses those verified fingerprints to check fresh reads. Change only the release checker for v0.12.

## Context

During the cut the Maintainer asked, “Yeah can git just be fed a list?” and then, “Kill it. Let’s fix it”. I stopped the release checks at `08c68cc4f`. The current comparison asks Git for the object format and the hash of each file. Across six passes over 1,870 files those two operations alone make 22,440 calls. The checked reader adds launch and validation work to each call.

## Proposal

In `dev/release/security_check.py`, keep checking the requested commit, complete path set, modes, file types, link containment, Windows index, and bytes at every checkpoint. Keep the integrity check in a separate bare clone and all portable sweep checks.

The parent and child each check their first tree before binding the shared Git reader. At that point, read local bytes exactly as today, including the target text for a symlink. Give each read a SHA-256 fingerprint and write the same bytes to a numbered file in a private temporary directory. Pass those generated paths to Git through the existing initial Git route with `hash-object --no-filters --stdin-paths`. Never send project paths. Use an unambiguous representation of the temporary names. Refuse errors, missing or extra output, malformed IDs, or any mismatch with the ordered tree listing. Remove the scratch copies after checking.

Keep the verified fingerprints and the corresponding commit, modes, and object IDs in memory for that process alone. On later passes use the checked Git reader to list the tree again. Require the same inventory. Reread and fingerprint every local file and link. The parent checks both the original and detached trees against its initial result. The child establishes its own result. No saved state or new Git reader permission. Keep the current single-object helper for the separate sweep.

## Rationale

Git still computes every Git object ID under the repository’s own format as required by [Safety Rule 12](../../../install/SAFETY.md#rule-12--git-owns-gits-facts-cairn-owns-policy). The later digest only answers whether those same bytes changed. The initial checks need temporary disk space for the current payload, about 48 MB on this cut. An unreadable file, an ambiguous scratch path, or a failed write stops the check. Later reads retain the checked reader’s input and output limits.

## Alternatives considered

Keeping the loop or looking up the format only once still launches Git per file. The existing batch reader supplies the detached checkout. Using it as the only comparison would rely on Git's returned object labels without independently hashing the contents. Giving Git the original paths would let it reopen files or follow symlinks.

## Documentation / doctrine surface

This is an internal change to the release checker. Update its comments. Keep release instructions, install files, and governance unchanged. The [documentation plan](../../DOCUMENTATION_PLAN.md) puts this decision in the development record.

## Evidence / verification plan

On Mac with Python 3.13.13 and Git 2.53.0 in the clean cut clone, the current checked calls took 8.32 seconds for 24 evenly spaced paths. That projects to about 11 minutes for one checked pass. The existing checked batch read and local comparisons took 0.55 seconds for all 1,870 regular files (47,791,836 bytes). Shared setup took 0.23 seconds. The direct path-list trial took 0.11 seconds. These are single measurements. The tree had no symlinks.

I also timed the original initial pass at 17.44 seconds. A second trial with the same tree, private numbered copies, and one Git hash list took 0.67 seconds. A later complete reread including the checked Git listing took 0.34 seconds. Both trials used a tree with no symlinks. Separately, Bandit on 219 targets took 3.85 seconds, the bare clone and integrity check took 2.79 seconds, materializing the checkout took 0.88 seconds, and verifying the sweep inputs took 0.91 seconds. I did not time a full secrets scan.

Use the existing checkout cases in `tests/release/test_security_check.py` through the graph at their release trigger. Use disposable probes for altered bytes, extra paths, links, and invalid hash results, mismatched object IDs, and a change between passes. Time the final release route with both reader paths. Restart Step 3 on the new candidate, including the bound Bandit command and the separate cut sweep. Carry no interrupted result forward.

## Signals the change is wrong

A changed file or malformed response passes, a link is followed instead of compared, the scanner trusts a replacement object, a valid candidate exceeds an existing limit, or Git still launches per file.

## Scope delta

**Scope delta**: preserved. Keep the release checks and their order.

## Review outcomes

1. Taken. Git independently hashes the bytes in each process before any later comparison uses them. A fresh read checks both the listed objects and the local bytes at every checkpoint.
2. Taken. The proposal identifies the initial Git route, later checked route, scratch cost, refusal cases, and end-to-end timing. The slow path is the repeated launches through the checked reader.

## Decision -- Maintainer -- 2026-12-15

**Tier**: heavy

**ACCEPTED**. The Maintainer wrote:

> Accept at heavy tier and proceed through the cut checks
