# Keep routine measurements local and give release records a home

**Author**: Codex
**Status**: revising
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-24
**Rules that apply**: dev/rules/planning-board.md, dev/rules/protected-surfaces.md, dev/rules/certifying-runs.md, dev/rules/conventions.md
**In brief**: Make Cairn’s measurement directory local and keep the few records needed for a release together.

## Decision summary

Ignore Cairn’s `dev/measurement/` directory. Keep certification evidence that a release still needs and the ceremony record in `dev/release/`. Historical files remain retrievable from the commits that recorded them. The migration has to identify every live reader before it moves a file, and it has to preserve each release check and any existing local outputs.

## Context

Cairn tracks 106 files under `dev/measurement/`, including 46 files of certification evidence and 30 in one ceremony-scripts folder. It already ignores local meter data and several ledgers there. The test graph stores its own working records in Git’s local administration directory. The v0.9 board also proposes moving `dev/ceremony-record.md` into the measurement folder, although the signing tool reads that record from a commit.

## Proposal

1. Make `dev/measurement/` local in Cairn’s checkout. Inventory its current readers and classify tracked files before changing the ignore rule. Preserve local data through the transition. Leave historical material accessible at the original Git commit and sequence the migration so a pull or upgrade cannot silently discard local work.
2. Put the minimum durable release record in `dev/release/`. Record the full candidate, host, interpreter, result and a stable evidence reference where a release requires them. Move reproducible scripts still used by maintainers to their existing tool or test home. Keep a raw report when an active gate or published release depends on its bytes.
3. Address the board’s ceremony move in the same implementation. Move the committed ceremony record to `dev/release/` and update its signing reader and instructions together. Keep the existing signed checks, required inputs, and authority. Prove that the normal release archive remains usable without the `dev/` tree. Cairn’s own checkout is the migration target.

## Rationale

Measurements help the person or agent doing the work. Release records have a longer life because a reviewer or another host may need to reproduce a verdict. Separate homes make it clear which files a new checkout needs and which ones it can generate locally.

## Alternatives considered

Keep individual ignore rules. That avoids a migration, but each new output can still become a tracked file by accident and release evidence stays mixed with local logs.

## Documentation / doctrine surface

Update `.gitignore`, the local development guidance, the release procedure and the existing ceremony record’s reader and runbook. The new directory’s README explains what belongs there and who uses it.

Proposed paths:
- `dev/release/`

## Evidence / verification plan

### Tests required

Reuse the existing release, ceremony and install checks that read the moved paths. Run their affected public checks once. Inventory the tracked tree and each active reference before and after the move. Show that a fresh checkout can run the required procedure and that the planned release archive carries everything its readers need.

### Examples / smoke checks

Generate a throwaway measurement and verify Git ignores it. Locate an earlier report from its recorded commit. Point the existing ceremony checker at a fixture with the relocated committed record and confirm it still rejects a missing or mismatched record.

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
