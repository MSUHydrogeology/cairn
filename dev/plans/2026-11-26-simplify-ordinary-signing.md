# Plan: Simplify ordinary signing preparation

**Source proposal**: dev/proposals/archive/2026-11-26-codex-simplify-signing.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-26
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Build summary

Give the Maintainer one folder and one short card for preparing and running ordinary signing.

Explain exactly when to enter the passphrase. Keep the proof of reviewed
fingerprint updates when refreshing the packet, and show the final changes
before the Maintainer decides to sign.

## Source proposal

Deliver items 1–3 of the accepted Step 5 proposal. The board retains item 4,
the separately finishable record-path transition, with its approval state.

## Scope

Put the operator card at the top of `release/REANCHOR_RUNBOOK.md`. Use the
same Python 3.13 executable throughout, including for `prepare-values`.
Use existing arguments and one private folder outside the checkout per
ceremony, with the verifier's new evidence subfolder below it. Keep the
values, packet, launcher, package and readout there. On a new candidate,
set the old packet, launcher, transaction, and reader-input output aside
within that folder. Preserve its checked stop records. Keep the existing
exclusive-create checks. The card points to the existing maintained
commands, identifies which actor runs each and gives one clean passphrase
instruction. Ordinary signing requires an attached terminal. When a prompt
is missing or unexpected, stop and inspect the command. Update the early
missing-terminal message in `release/repin.py` to point to the command card.
Keep `--check-only` noninteractive and keep the existing graphical option
for baseline installation and release-tag signing.

For an ordinary ceremony, use the existing raw Git blob lookup on the
three fixed `OUTPUTS` paths. Where the final bytes at the checked candidate
differ from the anchor, `prepare-reader` includes the already supported
per-file digests and final-change digest. Require and verify them against
the same anchor and candidate in the existing record check, and use the
existing display immediately before Summary 2. Its existing approval covers
that comparison. An unchanged ordinary end state still uses the earlier
record shape. A transition always retains its current checks and display.
The independent reader computes its own digests. Keep the history walk and
exact stop-record checks for every intervening changed pin commit, including
commits whose effect was later undone. The ordinary route stops on missing
proof or changed signing authority. It does not create retroactive proof.
This does not move the record or change its current accepted path.

**Reuse.** The earlier Step 5 review and the repository search found
`prepare_reader_inputs`, `check_record`, `net_change_lines`,
`check_stop_records`, and the existing disposable ceremony bed.

### Documentation / doctrine surface

The operator card and explanatory reference stay in the release runbook.
Keep the short signing note in the development-environment guide consistent.
Update source-owned Promises and exact Guards when their subject changes.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Put setup and prompt guidance in the card and reuse final pin evidence in the ordinary path | Both plan reviews | Cairn's release runbook and signing driver |

## Acceptance criteria

The current public commands can prepare one folder without overwriting
earlier evidence. An operator can identify the one signing prompt and the
required Python version from the card. An ordinary run with a reviewed
pin commit and exact final evidence reaches Summary 2. A stale final digest,
missing stop record, or authority change still stops on the ordinary path.
The check-only route reaches neither the key probe nor signing.

## Scope delta

**Scope delta**: preserved. The record location outcome remains on the
Step 5 board under the accepted proposal.

## Verification

Use the existing `tests/test_repin_ceremony.py` disposable bed to show the
ordinary confirmed-history case reaching Summary 2 and its mismatch refusal.
Reuse the existing no-stop-record and check-only cases. The positive case
declines signing. Use a single focused group and the prose checks. Ordinary
and Security Code Reviews follow. Real activation, signing, graph
certification and publication remain on their existing release routes.

## Plan review -- Codex (ordinary Reviewer) -- 2026-11-26

**Reviewed commit**: bd2a6d8079383a2c0c8ecfc5e51f5cc110007868
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. The plan gives the Maintainer one folder, one Python executable and a prompt instruction while preserving the independent reader and the ordinary signing authority. The record-path transition remains a separate accepted outcome.
2. **Best alternative.** Reuse the maintained `prepare-values`, packet, reader and ceremony commands and existing final-change evidence. The runbook already describes these routes; moving superseded outputs aside while retaining stop records makes a fresh candidate possible without discarding evidence.
3. **What would show it wrong?** A stale final digest or missing history stop record reaching Summary 2, an authority change passing the ordinary route, or check-only reaching the key would defeat the criteria. The plan names the existing disposable bed and focused positive and refusal controls.

**Rules weakened or lost?** None identified. The plan retains exclusive creation, history checks, transition checks, direct terminal signing and the existing graphical routes.

**Coverage and limits.** Static read of the committed plan, maintained runbook commands and reader-record and ceremony references in `release/repin.py`. Did not run tests or signing, inspect every recovery edge case, or perform Security Review. Elapsed: unknown. Tokens: unknown.
