# Plan: Keep routine measurements local in Cairn

**Source proposal**: dev/proposals/archive/2026-11-24-codex-local-measurements.md
**Status**: awaiting-plan-review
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

Classify the 106 tracked measurement files at the start of implementation
as routine outputs, historical records, active records or raw evidence
whose bytes an existing gate or release uses. Search exact files and
relative links, default directories and dynamically built filenames.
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
contents by copying outside the managed paths before a pull. Require a
regular destination, refuse collisions or ambiguous local sources, and
verify the copy before moving any tracked source. Move or untrack only
classified paths. Keep local originals until the copy is verified.
Do not alter Git history or change the current ceremony record or reader.

**Reuse.** Use Git history and the existing release evidence index, its
stable references, release checks and installer-owned scaffolding.
Existing local output readers keep their paths; only moved durable
inputs need reader changes.

### Documentation / doctrine surface

Use the existing local-development and release procedure guidance.
The approved `dev/release/` README covers retained records. Carry the
new ignore rule in Cairn's own checkout, with the usual changelog entry.

Proposed paths:
- `dev/release/` — retained release evidence in Cairn's checkout.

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
data and one collision before copying. Verify ignore behavior, existing
installed scaffolding and a representative historical lookup. Use the
prose and claim checks on edited guidance. Leave release checks on their
existing schedule.
