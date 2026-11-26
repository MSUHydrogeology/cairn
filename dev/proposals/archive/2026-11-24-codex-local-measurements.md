# Keep routine measurements local and give release records a home

**Author**: Codex
**Status**: accepted
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-24
**Rules that apply**: dev/rules/planning-board.md, dev/rules/protected-surfaces.md, dev/rules/certifying-runs.md, dev/rules/conventions.md
**In brief**: Make Cairn’s measurement directory local and keep the few records needed for a release together.

## Decision summary

Ignore Cairn’s `dev/measurement/` directory. Keep certification evidence that a release still needs and the ceremony record in `dev/release/`. Historical files remain retrievable from the commits that recorded them. The migration has to find every live reader and preserve existing local outputs and release checks. The ceremony record moves only after a separately approved transition from the current signed release rules.

## Context

Cairn tracks 106 files under `dev/measurement/`, including 46 files of certification evidence and 30 in one ceremony-scripts folder. It already ignores local meter data and several ledgers there. The test graph stores its own working records in Git’s local administration directory. The v0.9 board coordinates this work with the Step 5 move of `dev/ceremony-record.md`. The signing tool reads that record from a commit.

## Proposal

1. Make `dev/measurement/` local in Cairn’s checkout. Inventory its current readers and classify tracked files before changing the ignore rule. Preserve local data through the transition. Leave historical material accessible at the original Git commit and sequence the migration so a pull or upgrade cannot silently discard local work.
2. Put the minimum durable release record in `dev/release/`. Record the full candidate, host, interpreter, result and a stable evidence reference where a release requires them. Move reproducible scripts still used by maintainers to their existing tool or test home. Keep a raw report when an active gate or published release depends on its bytes.
3. Address the board’s ceremony move in the same implementation. Finish the current Step 2 ceremony on its reviewed record path. Relocate the record only through a separately approved authority transition. The authenticated predecessor selects the one valid record path for that transition. Refuse missing, duplicate, alternate-path or mismatched records. Keep the one record-only commit, prior signature and exact candidate, packet and launcher bindings. Preserve every existing release check. Prove that the normal release archive remains usable without the `dev/` tree. Cairn’s own checkout is the migration target.

## Rationale

Measurements help the person or agent doing the work. Release records have a longer life because a reviewer or another host may need to reproduce a verdict. Separate homes make it clear which files a new checkout needs and which ones it can generate locally.

## Alternatives considered

Keep individual ignore rules. That avoids a migration, but each new output can still become a tracked file by accident and release evidence stays mixed with local logs.

## Documentation / doctrine surface

Update `.gitignore`, the local development guidance, the release procedure and the existing ceremony record’s reader and runbook. The approved transition moves the record, reader and instructions together. The new directory’s README explains what belongs there and who uses it.

Proposed paths:
- `dev/release/`

## Evidence / verification plan

### Tests required

Reuse the existing release, ceremony and install checks that read the moved paths. Run their affected public checks once. Inventory the tracked tree and each active reference before and after the move. Show that a fresh checkout can run the required procedure and that the planned release archive carries everything its readers need. Exercise old-to-new record verification through the existing transition command. Give the transition reader records at both paths and require refusal.

### Examples / smoke checks

Generate a throwaway measurement and verify Git ignores it. Locate an earlier report from its recorded commit. Point the existing ceremony checker at a fixture with the relocated committed record and confirm it still rejects a missing or mismatched record.

#### Security preflight

1. The previously signed release rules supply the record-path authority.
   The committed candidate and record supply evidence, with the packet
   and launcher bound to the candidate. Candidate content cannot select
   the record path.
2. Keep the missing-record, wrong-candidate and wrong-digest controls in
   `tests/test_repin_ceremony.py`. The transition check must also reject
   a record at the wrong path or at both paths. The plan will exercise
   those cases on a disposable ceremony fixture.
3. At the existing ceremony trigger, `release/repin.py transition-packet`
   and `release/repin.py ceremony --transition` use the signed predecessor
   and the exact committed candidate and record. The archive remains usable
   without Cairn's `dev/` tree, including the development record.
4. A path or binding disagreement stops the ceremony before signing.
   Missing or unreadable data cannot select a fallback path.
5. Control of candidate content alone cannot choose the record path.
   Compromise of the trusted predecessor or its signing authority remains
   outside the protection this move adds.

### Independent scientific check

N/A. This changes development records and release paths.

## Signals the change is wrong

A release check loses an input, an adopter’s upgrade overwrites a local result, or a release’s recorded evidence can no longer be found.

## Scope delta

Preserved at opening.

## Assurance path

**Assurance path**: high-assurance. The move changes the committed path read by the signing ceremony.


## Review -- GPT-6.1 Terra -- 2026-11-25

Reviewed commit: `31e7046db8c578af2a356b7c764f97c8a06e8452`

**Tier**: usual
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: about 3 minutes
**Tokens**: unknown

**Foundations**

1. **Should this happen as framed?** Keeping release evidence while localizing transient measurements is useful, but the path-bound signing transition needs an executable continuity story. -- Proposal 2–3; `release/repin.py`, `RECORD_REL`; `tests/_gate_preflight.py`.
2. **Best alternative.** Keep the existing paths until the signed-authority transition is specified; this avoids breaking verification but leaves the mixed directory. -- Alternatives considered.
3. **What would show it wrong?** An archive or old-anchor transition failing, or accepting a mismatched ceremony record, would falsify the outcome. -- Evidence / verification plan.

**Blocking.** The signing-reader change has no required five-question Security preflight. Add S1–S5 naming the old signed authority and committed record inputs, missing/mismatched and wrong-path refusals, the actual signing and verification triggers and archive boundary, failure direction, and remaining compromised-authority threat. Specify preservation of old-anchor verification and a compatible reviewed transition instead of assuming prior signed code accepts the renamed record. Exercise that transition and missing or mismatched records through the existing public ceremony or checker.

**Coverage.** Static read of the proposal, template, board, current path readers and citations. No tests, signing, archive run or Security Review.

## Review -- GPT-6.2 Sol -- 2026-11-25

**Reviewed commit**: `31e7046db8c578af2a356b7c764f97c8a06e8452`
**Tier**: Security Review
**Findings**: raised
**Verdict**: REVISE
**Elapsed**: unknown
**Tokens**: unknown

1. **Should this happen as framed?** The records can move after the current ceremony and through an authority transition. The current path is fixed in `release/repin.py` and `tests/_gate_preflight.py`.
2. **Best alternative.** Keep local results outside Git, preserve exact historical Git references, and make the authenticated predecessor govern the record move. See Proposal items 1–3.
3. **What would show it wrong?** An alternate-path record is accepted or a required historical artifact becomes unreachable. See the existing record-only check and Proposal item 2.

**Blocking.** Replace the signing-reader sentences in Proposal item 3 with:

> Finish the current Step 2 ceremony on its reviewed record path. Relocate the record only through a separately approved authority transition. The authenticated predecessor selects the one valid record path for that transition. Refuse missing, duplicate, alternate-path or mismatched records. Keep the one record-only commit, prior signature and exact candidate, packet and launcher bindings. Preserve every existing release check.

Add under Tests required: “Give the transition reader records at both paths and require refusal.” Add under Security preflight: “At the existing ceremony trigger, the signed predecessor supplies the record-path authority. Candidate content is evidence and cannot supply that authority. A path or binding disagreement stops the ceremony before signing.”

**Coverage.** Static read of the exact proposal, template and record readers. The proposed text preserves the existing signing boundary. No tests, ceremony, or implementation review.


## Response -- Codex -- 2026-11-25

Usual and Security blocking findings accepted. The signed predecessor selects
the one valid path, and the plan must exercise the compatible transition and
its refusals. The five preflight answers name the authority, commands,
evidence and limits. The context now gives the board's actual record move.

**Elapsed**: unknown. **Tokens**: unknown.

### Withdrawn / superseded commitments

A direct path move is replaced by a separately approved authority transition.


## Decision -- Maintainer (scribed by Codex) -- 2026-11-25

**Tier**: heavy

**ACCEPTED.** Chat, 2026-11-25.

> Yes, accept it with the ceremony record move approved later.

The local-measurement and release-evidence work can proceed under the
accepted proposal. Moving the signing ceremony record and changing its
authoritative path require a separate Maintainer approval.

**Elapsed**: unknown. **Tokens**: unknown.


## Maintainer clarification -- scribed by Codex -- 2026-11-25

> To be clear there I meant that we will need to approve a recordkeeping, but I am fine with moving it

This clarifies the preceding Decision. Moving the ceremony record to
`dev/release/` is approved. The recordkeeping arrangement requires
separate Maintainer approval before the new path becomes authoritative.
The proposal's reviewed transition and release checks apply.

**Elapsed**: unknown. **Tokens**: unknown.
