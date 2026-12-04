# Plan: Resume Meter from checked log bookmarks

**Source proposal**: [Read new Meter replies from their saved positions](../proposals/archive/2026-12-04-codex-meter-bounded-resume.md)
**Status**: implementing
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-04
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Build summary

Resume each provider from its saved position and recover Step 2 implementation usage without raising Meter's read limits.

## What exists

The blocked Codex log held 527 MiB; only about 32 MiB followed its verified bookmark. The ordinary Codex path replayed the transcript to rebuild context. Claude and Antigravity already seek to the bookmark but may need earlier metadata. Meter already validates bookmarks, parses each provider, batches a read, and merges usage into the ledger.

## The work

- Use the existing approved-file stream. Check device, inode and the last complete-line digest before reusing earlier context or publishing any new rows. Read a bounded opening header and recent complete metadata through the same file handle. Charge those reads to the existing provider and refresh budgets. Keep raw context out of the ledger and public reports.
- Resume eligible direct Codex logs at their bookmark. Require the original supported header and its saved owner. Use verified local metadata for turn attribution. Publish complete lines and advance their cursor together; report a partial read if more bytes remain. Copied forks keep the existing whole-history proof, and a resumed suffix is never parent history for a fork.
- Use the verified first record for Antigravity's delegation on append. Use nearby verified Claude launch context for a later result; use the existing delegation checks when applying a matching, unambiguous proof to retained reply evidence. Context alone supplies no usage. Evidence outside the bounded window cannot create a link.
- Keep the usage ledger schema and source scope. Update the Meter guide and the byte-identical shipped reader. No doctrine change.

## Scope check

Repairs bounded source reads and relevant attribution in all three consumers. Existing timing authority, receipt privacy, and source eligibility stay in force.

## Shown working

Drive the public refresh against fixtures. Exercise a Codex append when the whole file exceeds its configured read limit, context-dependent attribution, an invalid bookmark, the unsupported copied-fork boundary, and a repeat refresh with stable totals. Exercise Claude and Antigravity appends across refreshes with attribution where proof is available. Run the live refresh, isolate the three Step 2 plan rows, and identify any coverage limits. Use only the named checks.

## Plan review -- Codex (Reviewer) -- 2026-12-04

The plan needs a negative attribution check for bounded context. I read the accepted proposal, plan, approved stream, provider readers and existing Meter fixtures at `85738aac`. I did not open the live ledger or run tests.

1. **Show that unproved context cannot assign a reply.** The plan promises that evidence outside the bounded window cannot create a link and that Claude proof must be unambiguous, but its named checks cover successful attribution and an invalid bookmark, not missing or conflicting metadata at a valid bookmark. Add a public refresh case where earlier context is outside the window or conflicts with a later reply, and assert that the reply is not assigned to an unsupported run or plan while its usage and cursor are handled according to the stated partial-coverage rule. Apply the check to the provider-specific path that uses that context, including a delegation mismatch where relevant. Evidence: this plan's Work and `dev/tools/meter.py::read_records` and `_scan_sources`.

**Foundations**:

1. **What already exists?** The approved-file stream validates bookmarks and budgets reads; the provider readers and ledger already own identity, attribution and deduplication.
2. **Is the arc complete?** The plan covers all three providers, copied forks, the shipped twin and the live report. The negative context case above needs an explicit check.
3. **Is there a simpler set of changes?** Reuse the checked stream and existing provider evidence rules; context outside the bounded read can remain unknown.

## Plan Security Review -- Codex Sol (Security Reviewer) -- 2026-12-04

The resumed reader needs to keep each batch tied to one checked source and preserve the whole-history rule for copied forks. I read the accepted proposal, the plan, the stream, the provider readers and the fork proof at `85738aac`. I did not open the live ledger or run project tests.

1. **Check the batch again before publication.** The stream checks the saved identity and digest before reading, and the scanner turns the stream's starting identity into the next cursor (`dev/tools/meter.py` lines 1687–1699, 1714–1745 and 3753–3779). The plan adds separate opening-header and nearby-context reads to the same handle. The initial bookmark check establishes where the read can start. It does not establish that separately read context and reply bytes remained consistent through the end of the read. Keep the checked handle, path identity and bounded read together through the final source check. If the source changes so those reads cannot be verified together, keep the old cursor and publish none of that batch. Show this through public refresh with a controlled source-change result after the initial bookmark check. Assert partial coverage, stable prior totals and no cursor advance for that file.
2. **Keep copied-fork parent selection on whole-history evidence.** Both `_is_fork_parent` and `_verify_copied_forks` select parent candidates by owner, session and header, and `_read_fork_parents` treats a file key read in the current run as already checked (`dev/tools/meter.py` lines 3578–3595 and 3815–3849). An incremental batch can carry the same header fields as a full batch. Require explicit complete-history evidence in both checks, and count a suffix as neither proof nor a reason to suppress the existing bounded whole-parent lookup. If that lookup cannot finish within its limits, defer the affected proof. Exercise a previously verified fork with its parent also read incrementally in that refresh. Show that only an eligible whole-parent read can support the proof, and that a budget stop leaves it unresolved.

**Foundations**

1. **What already exists?** The stream verifies bookmarks, the ledger commits complete rows with their cursor, and the fork verifier already has a bounded full-parent lookup.
2. **Is the arc complete?** The plan preserves the right boundaries in principle. The source check must govern publication, and both fork paths must distinguish a suffix from full evidence.
3. **Is there a simpler set of changes?** Keep the final source check in the shared stream and use one eligibility condition for complete fork history at both call sites.


## Plan review response

Verify the same open file and its named entry through the context and suffix
read. Discard the batch and keep the old cursor if it changes. Add public
negative cases for conflicting turn evidence and for a changed source.
Only whole batches qualify as copied-fork parent evidence in both paths. A
suffix cannot keep the existing bounded parent re-read from being considered.

## Implementation

The shared stream checks the saved position, reads bounded provider context
through the same handle, and checks again before Meter advances the cursor.
Codex appends bypass the whole-log limit. Copied forks still need bounded
whole-history evidence. Claude and Antigravity use checked earlier context
to keep delegation attribution across refreshes.

Seven focused Meter cases passed on macOS, including repeat refresh,
conflicting context, an in-flight file change, an oversized copied fork,
and delegation across refreshes. The shipped reader matches the local copy.
