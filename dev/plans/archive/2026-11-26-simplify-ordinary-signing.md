# Plan: Simplify ordinary signing preparation

**Source proposal**: dev/proposals/archive/2026-11-26-codex-simplify-signing.md
**Status**: archived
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

Keep the separate refusal for outstanding AST or lockfile transactions in
ordinary signing. Final pin evidence does not authorize those updates. The
new evidence applies only to ordinary anchored runs. First-run, baseline
and transition rules remain in place. Compare the final digest before
launcher validation. Check-only takes the same record and history paths.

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
Reuse the existing no-stop-record and check-only cases. Use the same bed to
show that exact final evidence cannot bypass an outstanding transaction.
The positive case declines signing. Use one focused group and the prose checks. Ordinary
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

## Plan review -- Codex Sol (Security Review) -- 2026-11-26

Reviewed commit: bd2a6d8079383a2c0c8ecfc5e51f5cc110007868

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: raised
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Yes after preserving the refusal for outstanding pin updates explicitly. Existing record checks bind the sole parent, record path, prior anchor and raw candidate pin digests (`release/repin.py:2903`, `release/repin.py:3113`).
2. **Best alternative.** Reuse the existing final-change check and display while keeping the pin history check and the signer's terminal prompt (`release/repin.py:2706`, `release/repin.py:3431`, `release/repin.py:3456`).
3. **What would show it wrong?** Exact final evidence bypassing an outstanding update, a missing stop record or stale proof passing, or check-only entering the key probe (`release/repin.py:3320`, `release/repin.py:3382`, `release/repin.py:3391`).

**Blocking.** After Scope's pin-history paragraph, add: “Keep the existing outstanding-transaction refusal for ordinary runs. Final pin evidence does not authorize an unperformed AST or lockfile update. Apply the new evidence only to an ordinary anchored run. Keep first-run, baseline and transition rules in place. Compare the final digest in the existing record check before launcher validation. Check-only takes the same record and history refusal paths.” In Verification add: “Use the existing ceremony bed to show exact final evidence cannot bypass the outstanding-transaction refusal.” That refusal runs separately from record validation and pin history.

**Rules weakened or lost?** The correction retains all three checks. The plan keeps the signer, terminal boundary and separate activation.

**Coverage.** Static read of the committed plan, accepted proposal, reader preparation, raw Git and record checks, stop history and signing entry. No tests, keys, signing or ref changes. Elapsed and tokens: unknown.

**Author response.** Applied the specified guard and verification correction in place. It preserves the existing authority, scope and refusal order. Elapsed and tokens: unknown.

## Implementation -- Codex -- 2026-11-26

Reviewed candidate for both code reviews: `7059e12e21bf7b2c840eae78b0332ae28e39deed`.
The card puts setup, refreshed files and the passphrase prompt in order.
The ordinary path uses Git blob identities to require the final comparison
when a pin differs from the anchor. The existing reader and ceremony
independently bind that comparison before launcher validation. History
proof and the outstanding-transaction refusal still apply.

Five focused scenarios passed on macOS with Python 3.13.13. They cover
reviewed lock and AST changes, mismatch before validation, missing history
proof, an outstanding transaction, check-only without key access, and the
transition display. Two initial fixtures lacked the lockfile expected of a
real checkout; only those cases and the related lock fixture were rerun.
Claim and link checks passed. No live key, other host, or release operation.
Elapsed: unknown. Tokens: unknown.

**Benefit versus cost**: worth it -- one folder and clear prompt order;
cost 35 seconds across the two focused batches; remaining burden three
existing digest fields on changed candidates. Revisit if the next ordinary
ceremony still needs extra instructions.

## Code review -- Codex (ordinary Reviewer) -- 2026-11-26

**Reviewed commit**: 7059e12e21bf7b2c840eae78b0332ae28e39deed
**Verification record**: ef66703651f1e87610f22f360057843d0f613969
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. Ordinary anchored runs with changed final pins require the reader's exact candidate evidence before launcher validation and show the comparison before Summary 2; the card tells the Maintainer when to check it and enter the passphrase.
2. **Best alternative.** The implementation reuses the existing raw-blob comparison, record checker, final-change display and stop-record history rather than adding another evidence format. Unchanged ordinary pins retain the previous record shape; transition and first-run controls remain distinct.
3. **What would show it wrong?** A stale final comparison or missing history proof reaching signing, an outstanding transaction being bypassed, or check-only touching the key would defeat the plan. The implementation retains these gates and the recorded focused cases cover the named paths, with the positive case declining Summary 2.

**Rules weakened or lost?** None identified. The card retains the independent reader, terminal signing and separate graphical routes, and explains recovery without discarding stop records.

**Coverage and limits.** Static review of 7059e12e, the plan and verification at ef667036, including the ordinary and transition branch, pre-validation record check, history and outstanding-transaction checks, card and changed fixture. No test reruns, live signing, other platform checks or Security Review. Elapsed: unknown. Tokens: unknown.

## Code review -- Codex Sol (Security Review) -- 2026-11-26

Reviewed commit: 7059e12e21bf7b2c840eae78b0332ae28e39deed

Verification record: ef66703651f1e87610f22f360057843d0f613969

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: none
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. Ordinary final-pin evidence applies when the driver is anchored, authority is unchanged and a fixed pin blob differs. The record and digest checks run before launcher validation (`release/repin.py:2915`, `release/repin.py:3318`).
2. **Best alternative.** Reuse the existing digest display and keep the independent stop-history and outstanding-transaction refusals. The check-only route still returns before the key probe (`release/repin.py:3390`, `release/repin.py:3399`).
3. **What would show it wrong?** Stale evidence passing, exact evidence bypassing an unperformed update, or a passphrase prompt before final approval. The changed fixture checks both modes on mismatch, then verifies valid evidence reaches Summary 2 and still refuses an outstanding transaction (`tests/test_repin_ceremony.py:868`).

**Rules weakened or lost?** None identified. The terminal, environment and signer handoff remain. The changed positive case declines at Summary 2. The retained fresh-packet case still exercises signing after an exact reviewed pin commit (`tests/test_repin_ceremony.py:2564`).

**Coverage.** Static read of the committed diff, pin and key-check order, operator card and fixture evidence. No suite rerun, probes, live key use, signing or ref changes in this review. Elapsed and tokens: unknown.

## Closeout -- Codex -- 2026-11-26

The ordinary and Security Code Reviews accepted. No issue is assigned to
this plan. The new behavior is checked in disposable repositories. The
current signed driver still governs real ceremonies. The board retains
both the changed-driver signing work and the separate record-path move.
The current transition could not establish the approved old-path check
while activating a changed driver. The record remains at the old path.


Meter was unavailable at archive preparation. A 2026-11-26 refresh
recovered the usage tied to this plan through archive commit `a621f19b`.
Later activity is outside the table. Coverage is partial. Independent
review usage and meter-measured test wait are unreported. Recorded focused verification took 35 seconds.

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| implementation | gpt-6.2-sol | high | 100 | 1848999.2 | unknown |
| plan-author | gpt-6.2-sol | high | 18 | 1409027.4 | unknown |

Commits: 10 before the archive commit (changed the plan or name it).
