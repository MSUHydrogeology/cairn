# Plan: Separate Cairn's release and adopter scan policies

**Source proposal**: dev/proposals/archive/2026-11-25-codex-security-consolidation.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-26
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Build summary

New installs get a scan policy with an empty list of exceptions.

An upgrade keeps the project's own policy. Cairn's release scans use
the separately committed policy containing their reviewed exceptions.

## Source proposal

Deliver item 1 of the accepted security consolidation. The Step 4 board
keeps shared code and Git-reader verification as the other accepted outcomes.

## Scope

Copy the current reviewed policy byte for byte to
`dev/release/portable_security_policy.json`. Empty the fingerprint list in
the shipped and self-hosted defaults.
Keep the policy schema, installed location, optional module, and command.
Update the self-hosted policy's lock hash via the existing path-scoped
`upgrade --finalize` route. Preserving the installed policy is intentional for
projects carrying an older default too. The upgrade guide tells owners to
review their existing exceptions and remove any their project does not need.

In the existing stage classifier, match only the canonical verbatim
source/destination pair for this policy. After the existing directory
check, use the guarded regular-file read for this pair. An existing regular
policy is an up-to-date, non-advancing row regardless of its baseline hash.
Keep the absent-file behavior and seed the default when adding the module.
Unsafe paths still fail through the existing guards. In apply, refuse any
staged replacement of an existing policy at this exact tracked pair and
tell the user to re-stage. Apply keeps the lock record for a kept policy;
the usual path-scoped finalize remains available for local edits. Other
files retain their existing staging, conflict and acknowledgment rules.

Use the fixed release policy path in the documented Mac cut clone and in
the frozen-history dispatcher's verified detached checkout. Use the sweep
runner's existing policy parser, including before a detached callback can
report success. In the frozen join, use the existing committed-blob lookup
and bounded set of requested blobs for the fixed policy and runner paths
at the verified candidate. Require regular committed files, validate the
policy with the runner's existing parser, and compare the SHA-256 digests
of those bytes to both records. Keep the full-mode CLEAN and existing
manifest and history checks. Preserve the strict refusal if the policy
is absent, invalid, or does not match. The release policy ships to no
adopter.

**Reuse.** The installer search found an existing report-only upgrade
row, no-follow regular-file read and path-scoped lock finalization.
The release checker already has exact detached checkout verification,
committed blob reads, and native record checks. The portable runner
already parses and validates policy. Keep these paths and formats.

### Documentation / doctrine surface

Explain policy ownership in the portable sweep guide and its shipped
source, the adopter upgrade guide, and Cairn's release guide. Index the
Cairn policy in the release record README. Update source-owned Promises
and affected Guards. Record the adopter-facing change at archive.

Proposed paths:
- `dev/release/portable_security_policy.json`

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Move the reviewed entries and preserve adopter-owned policy through upgrade | Both plan reviews | Empty default and policy-preserving upgrade |
| C2 | Select the Cairn policy in both release routes and verify native record identities against the same candidate | C1 | Updated release checks and instructions |

Start with independently editable files. Reconcile Step 2's and Step 3's
changes in the portable sweep test before editing that shared test. The
exact verification candidate includes the current native test roster.
Signing and the release scan stay in the release procedure.

## Acceptance criteria

- C1. A fresh install of the module has the same three files and a valid
  empty exception list. Applying a real staged update to another file
  keeps a previously populated policy byte for byte even when the old
  lock says it matches the previously shipped policy. No force or
  acknowledgment is needed for that policy. An unrelated review-only
  file retains its existing gate.
- C2. Both release routes use the Cairn-only policy of the candidate.
  A missing or invalid release policy cannot borrow the adopter policy.
  The frozen-history join refuses a record that does not match the
  candidate's runner or policy, even if both host records agree.
  CLEAN in full mode and the existing history controls still apply.

## Scope delta

**Scope delta**: preserved. The other two accepted outcomes stay on the
Step 4 board.

## Verification

Use the existing fresh-install and module-upgrade fixture for the
installed path and regular stage/apply, with only the new public promises
added to its assertions. Use the existing frozen-history record/join
adapter to check the candidate path and digest agreement. Use disposable
missing, invalid and mismatched policy controls in the same adapter,
retaining permanent checks only for distinct public refusals. Read the
documented Mac command against the checked-out candidate and use the
runner's existing policy-refusal path. Neither the adapter nor the Mac
command check requires a real release scan. Run applicable prose gates
and one focused verification round, with independent ordinary and
Security Code Reviews. Resolve required integrity findings in scope;
expected baseline changes go through the separate release operation.
