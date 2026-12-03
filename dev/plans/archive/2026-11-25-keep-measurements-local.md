# Plan: Keep routine measurements local in Cairn

**Source proposal**: dev/proposals/archive/2026-11-24-codex-local-measurements.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-25
**Rules that apply**: dev/rules/planning-board.md, dev/rules/protected-surfaces.md, dev/rules/certifying-runs.md, dev/rules/conventions.md
**In brief**: Keep routine measurement outputs on the machine that makes them and preserve the records tools and releases still need.

## Build summary

Cairn gets one local measurement ignore rule and one home for its retained
release evidence. Existing work remains recoverable during the move.
The install and release checks continue to find the data they use.

## Source proposal

Carry out items 1 and 2 of the accepted local-measurements proposal.
The Maintainer approved moving the ceremony record and reserved separate
approval of the recordkeeping arrangement. The board carries that transition.

## Scope

Classify the 106 tracked measurement files before changing the ignore rule.
Move the 46-file certification evidence directory, the three dated
certification reports, the Gitleaks support ledger, and the two secrets-scan
records to `dev/release/` (52 files total). Keep the measurement README, the
three live incident ledgers, the Windows native rerun cited by the current
architecture review, and `queued-issue-drafts.md` tracked at their current
paths. Untrack the other 48 historical files without deleting their local
copies. `dev/release/README.md` lists those files by root name or complete
directory group and records their exact source snapshot. Search exact files and relative links, default directories
and dynamically built filenames.
Check the release procedure, certifying evidence index, local development
guide, board, issue-closeout observation ledger, and the existing
Gitleaks version-support ledger reader. Keep current checked evidence byte
identical; update its live readers in the same commit as the move.

Put retained release evidence and a short contents and history pointer
in `dev/release/`. Keep the candidate, host, interpreter, result and
stable reference when required. Rehome scripts still used to reproduce
evidence in their current tool or test family. Keep historical data
retrievable from its original commit and use one exact snapshot reference
for an archived group. Keep adopter install paths intact, including any
tracked directory scaffolding that Cairn installs for itself.

Add the Cairn repository ignore rule for routine measurement outputs.
For the developer migration, preserve tracked modifications and untracked
contents by copying outside the managed paths before a pull. Copy into a
private regular directory outside the managed paths. Check source and
destination components without following links or junctions. Copy only
regular files and directories, preserve local originals, and stop on an
unreadable entry, collision, ambiguous source, or unsupported file type
before moving any tracked source. Verify the copy before moving or
untracking only classified paths.
Do not alter Git history or change the current ceremony record or reader.

**Reuse.** Use Git history and the existing release evidence index, its
stable references, release checks and installer-owned scaffolding.
Existing local output readers keep their paths; only moved durable
inputs need reader changes.

### Documentation / doctrine surface

Use the existing local-development and release procedure guidance.
The approved `dev/release/` README covers retained records. Carry the
new ignore rule in Cairn's own checkout, with the usual changelog entry.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Inventory files and live readers, then rehome retained evidence and active records | Plan reviews complete | Release record home, reader and link updates, named historical location |
| C2 | Apply the ignore rule and verify the safe local transition | C1 | Cairn ignore and local development migration guidance |

## Acceptance criteria

**C1.** Active records have one functioning home and required raw reports
have identical hashes. The Gitleaks ledger and other live readers still
reach their inputs. Historical material is reachable at the recorded
commit, with no unresolved live link. The current ceremony path is intact.

**C2.** A disposable old checkout preserves modified tracked and untracked
sentinels through the documented migration. A collision preserves both
inputs and stops rather than overwriting either. New generated outputs
are ignored. Existing installer structure and local output tooling remain
usable.

## Scope delta

Items 1 and 2 are this plan. Item 3 retains the exact existing ceremony
record path until its reviewed transition and recordkeeping approval,
as recorded on the Step 5 row.

## Verification

Compare moved raw evidence hashes without reopening any external scan.
Resolve the live links and exercise only named public readers whose input
route changes. Walk one disposable migration with modified and untracked
data, one collision, and one linked source or destination whose target
remains untouched. Verify ignore behavior, existing
installed scaffolding and a representative historical lookup. Use the
prose and claim checks on edited guidance. Leave release checks on their
existing schedule.

## Plan review -- GPT-6.1 Terra -- 2026-11-25

```
Reviewed commit: d5bee5c49d9b8e087406ec080e291dd69af97ad8
```

**Obligation**: Internal
**Tier**: Internal
**Findings**: none
**Verdict**: ACCEPT
**Elapsed**: about 3 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** The inventory distinguishes active records and byte-dependent evidence from routine outputs; the separately approved ceremony transition stays queued. -- Scope; Scope delta.
2. **Best alternative.** Reuse existing readers, release evidence index and Git history, with a verified local copy before moving tracked sources. -- Scope, Reuse.
3. **What would show it wrong?** A lost modified or untracked sentinel, overwritten collision, broken live reader or changed required report hash would falsify the outcome. -- C1–C2; Verification.

**Rules weakened or lost?** The ceremony record and reader remain unchanged and release checks retain their existing triggers. -- Scope; Verification.

**Coverage.** Static read of the plan, accepted proposal and named ceremony and measurement readers. No tests, migration, release operation or Security Review.

## Plan review -- GPT-6.2 Sol (Security Review) -- 2026-11-25

```
Reviewed commit: d5bee5c49d9b8e087406ec080e291dd69af97ad8
```

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

1. **Should this happen as framed?** Yes, with an explicit backup-path boundary. Scope keeps counted active evidence byte-identical and leaves the current ceremony path intact.
2. **Best alternative.** Preserve the exact historical Git locator and use a verified local copy before moving classified tracked sources. See Scope and the accepted proposal's first two items.
3. **What would show it wrong?** Copying through a link, changing active evidence bytes, or changing the current ceremony reader would violate Scope.

**Blocking.** In Scope, replace the text from “For the developer migration”
through “Keep local originals until the copy is verified” with:

> Before a pull, preserve tracked modifications and untracked contents in a private regular directory outside the managed paths. Check source and destination components without following links or junctions. Copy only regular files and directories, preserve local originals, and stop on an unreadable entry, collision, ambiguous source, or unsupported file type before moving any tracked source. Verify the copy before moving or untracking only classified paths.

Add to Verification: “Show that a linked source or destination stops the
migration and leaves its target untouched.”

**Coverage.** Static read of the exact plan, accepted decision and clarification. No tests, writes to data, or ceremony operations.


## Response -- Codex (plan author) -- 2026-11-25

Accepted the Security Review finding. The copy checks each component
without following a link, refuses non-regular entries and collisions,
and preserves the originals. The disposable check includes one linked
path and confirms its target stays intact.

**Disposition**: ready-to-implement
**Elapsed**: unknown. **Tokens**: unknown.


## Implementation evidence -- GPT-6 Luna (Implementation) -- 2026-11-25

C1 is in `ab17df39` and `390ea1d8`. The first commit added the retained records under `dev/release/` and updated their live readers. The second removed the prior tracked paths and untracked 48 history-only records while keeping the local files in a verified private copy until C2. The 46 files in `certification-evidence/` matched their original Git bytes. The Gitleaks test and source ledger now use the new release path. The ceremony record and its reader were not changed.

C2 is in `833df72f`. Cairn's ignore rule and local migration instructions are in place. I restored all 48 history-only files under their ignored paths, verified each file against both the private copy and the pre-move Git snapshot, and removed the temporary backup. The retained `dev/measurement/README.md` remains tracked.

The changed Markdown claim checks passed; `git diff --check` passed; the two portable-sweep runner copies remain byte-identical. I did not run tests or the disposable migration collision and link controls. The coordinator will run the agreed focused checks after review.


## Code review -- GPT-6.1 Terra -- 2026-11-25

```
Reviewed commit: 833df72f304a546962ae22df9dd32485a3f1d9fd
```

**Other reviewed commits**: `ab17df39067f7f32367b10f29402c5b31e5980ef`, `390ea1d89edc4056b11e18fede4c1ebe3462d675`
**Obligation**: Internal
**Tier**: Internal
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: about 4 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Classifying active evidence and retaining history supports local measurements, but the migration procedure and checked ledger need correction. -- Scope; findings below.
2. **Best alternative.** Reuse Git history and existing readers with one concrete safe copy procedure. -- Scope, Reuse.
3. **What would show it wrong?** A lost modified sentinel, changed checked evidence, or inaccessible active ledger would falsify delivery. -- C1–C2.

**Blocking 1.** `dev/rules/development-environment.md` requires a local copy operation that refuses links, unreadable entries, unsupported types and collisions, but names no operation or executable procedure. Add one concrete, tested backup and restore procedure to that existing guide; a self-contained standard-library Python 3.12 code block is permitted. Demonstrate the documented route with the plan's modified, untracked, collision and linked-path controls.

**Blocking 2.** The moved Gitleaks ledger is checked by `test_shipped_admitted_artifacts_match_evidence_ledger`, but its bytes gained a blank line and promise comment. Scope requires current checked evidence byte-identical. Restore `dev/release/gitleaks-version-support.md` byte-for-byte from its original source; retain a live index promise and the existing test Guard without modifying the ledger. Compare its hash to the source.

**Coverage.** Static read of the three commits, development guide, ledger reader and history index. No migration, tests, external scan or Security Review.

## Code review -- GPT-6.2 Sol (Security Review) -- 2026-11-25

```
Reviewed commit: 833df72f304a546962ae22df9dd32485a3f1d9fd
```

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

1. **Should this happen as framed?** Yes, with no-follow checks at restore. The current ceremony record and readers are unchanged.
2. **Best alternative.** Preserve the evidence and historical reviews as written. Use the current index for locator changes and the existing test for the ledger input.
3. **What would show it wrong?** A post-pull restore through a linked parent, or a rewritten historical attestation, would breach the accepted boundaries.

**Blocking.** Add to the restore step in
`dev/rules/development-environment.md`: “Before each restore, check every
component of the backup and destination without following links or junctions.
Restore exclusively to an absent destination. Stop on unreadable paths,
nonregular source entries, links, or collisions and keep the backup.”
Include a linked restore parent in the disposable example.

**Blocking.** Restore the two rewritten lines within the historical Gitleaks
Security Review to their old bytes. Put current routing outside the review.
Revert the comment-only change to both lock-tracked sweep runners. The test
owns the live ledger path.

**Coverage.** Static read of `ab17df39`, `390ea1d8` and `833df72f`, with
committed object-ID comparisons confirming the raw reports' byte identity.
No tests, scans, migration or ceremony operations.


## Response -- Codex (coordinator) -- 2026-11-25

Closed both reviews in `5a87ee07`. Backup and restore use the same
tested no-follow procedure. The checked ledger, historical review and
runner twins match their prior bytes. The current evidence index owns
the routing promise, and the test guards the exact ledger. The
existing claim checker config recognizes the ledger's single historical
self-citation while its current reader uses the new path.

**Elapsed**: unknown. **Tokens**: unknown.

## Implementation closeout -- Codex -- 2026-11-25

C1 held. All 45 raw certification reports and the checked Gitleaks
ledger match the old committed bytes. Git still resolves a representative
historical record. The active index, links and ledger reader resolve.
The current ceremony record and readers match the prior bytes. The
existing ledger-reader contract test passed once; it runs no scan.

C2 held. The documented operation preserved modified tracked and untracked
sentinels through backup and restore in disposable checkouts, including
a refused pull on the modified checkout. A destination collision, linked
input and linked restore parent all stopped without changing their targets.
The restored files were ignored. The implementer separately verified all
48 local historical copies against their original Git bytes and removed
the temporary backup. The live ledgers, issue draft and installed guidance
remain available. No release checks or portable sweep ran.

Both code reviews assessed the C1 and C2 commits against the governing
Scope, Sequence, Acceptance criteria and Verification.

Dispositions: none.

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment. No measured rows match this plan.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown |

Commits: 0 before the archive commit (changed the plan or name it).

**Elapsed**: unknown. **Tokens**: unknown.
