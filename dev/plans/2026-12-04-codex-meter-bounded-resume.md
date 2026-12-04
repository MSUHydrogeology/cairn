# Plan: Resume Meter from checked log bookmarks

**Source proposal**: [Read new Meter replies from their saved positions](../proposals/archive/2026-12-04-codex-meter-bounded-resume.md)
**Status**: awaiting-plan-review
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
