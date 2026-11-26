# Make Cairn's signing procedure easier to run

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Review**: usual + Security Review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-26
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

Prepare a signing run in one working folder with Python 3.13 and tell the
Maintainer exactly when the signer will ask for a passphrase.

Keep the pop-up on the two paths that already support it. For the ordinary
ceremony, make the terminal prompt predictable and catch a missing terminal
before signing. Let routine fingerprint updates proceed once their final
bytes have been independently reviewed. Keep one signed-procedure location
for the reader's record, which identifies exactly what the reader checked.
The approved move puts it under `dev/release/`. This decision approves
how the new location takes effect. The work changes the maintained signing
tool and runbook. It takes a reviewed transition to activate the change.

## Context

`release/REANCHOR_RUNBOOK.md` already describes both prompting paths.
The ordinary ceremony isolates its signing environment and requires a
terminal. The local graphical prompt has worked for a baseline install and
manual tag signing. The commands also pass separate paths for temporary
evidence, values and the signing package.

The [earlier simplification plan](../plans/archive/2026-11-20-simpler-reanchor-ceremony.md)
made named, reviewed pin updates work for the transition route. It
explicitly left the ordinary route's refusals in place. The
[record move decision](archive/2026-11-24-codex-local-measurements.md)
approves the destination and reserves recordkeeping for a separate decision.
The current driver and the maintained layout check still expect the old path.

## Proposal

1. **One place to work.** Use the existing commands and path arguments with
   one Maintainer-selected folder outside the checkout for a signing attempt.
   Put temporary evidence, values, packet, launcher, package and run output
   in it, with the new-path and no-overwrite checks intact. Give the operator
   one short command card. Start with Python 3.13 and use the same recorded
   interpreter throughout. Keep the reader's signed-procedure record in Git.
2. **One clear point to type.** Before signing, tell the operator where the
   passphrase should appear, what to do if no prompt appears, and when to
   stop. Use the existing terminal check or a check-only diagnostic at the
   earliest useful point. Keep the ordinary ceremony on its direct terminal
   path with no prompt program supplied by the candidate, and retain the
   documented pop-up option for baseline installation and manual tag signing.
   Keep secrets with the operator and existing signer.
3. **Ordinary updates with scope.** Reproduce the remaining routine-lock
   stop in the existing disposable ceremony fixture. Where ordinary signing
   rejects solely because an already reviewed generated pin changed, reuse
   the independent reader's exact digests and the existing final-change
   display for the named lock and AST files. Missing, stale or mismatched
   review evidence and actual changes to the rules that establish signing
   authority keep their refusal or reviewed transition routes.
4. **One authoritative record location.** Move the committed record to
   `dev/release/ceremony-record.md`. Preserve the independent reader and
   the record-only commit directly after the reviewed candidate. Each
   procedure gets its path from its verified version of the signing rules.
   The old signed procedure keeps its existing record path until a separately
   authorized and verified transition takes effect. Review the producer,
   consumers and transition together. A renamed path by itself changes no
   trust setting. The activated procedure requires the new path and has no
   fallback; the earlier record remains in Git history. Stop if the existing
   transition cannot prove that sequence without weakening a current check.

Proposed paths:
- `dev/release/ceremony-record.md`

## Rationale

The reader and signing driver already do the verification. Clearer inputs
and fewer places to look remove manual work while retaining evidence and
the points where the Maintainer acts.

## Alternatives considered

Route the ordinary ceremony through a graphical passphrase helper too.
That adds another credential-handling program to the signing path, beyond
the two existing prompt routes. Use the direct terminal prompt there.
Accept either record path indefinitely. That leaves two possible sources
for one decision. Move once under the reviewed transition.

## Documentation / doctrine surface

Update the operator card and reference in the release runbook, the local
signing guidance, and the release-record index. The signing driver and
affected checks carry their changed Promises and Guards. No adopter
workflow changes.

## Evidence / verification plan

Use the existing disposable ceremony and layout fixtures. Check the short
card against the actual command, an ordinary reviewed lock change, refusal
without its matching record, and exact record selection before and after
transition. Observe signer entry and environment with a stub and no live
private key. Check only changed public behavior. Real signing, approval of
the transition and release verification stay with the existing release work.

#### Security preflight

- **S1.** The Maintainer supplies the working folder and interpreter.
  Verified signing rules supply the authoritative record path. The independent
  reader supplies the exact candidate and evidence digests.
- **S2.** Use the existing stale-record and stage-boundary controls. Check
  that a superseded path cannot stand in for the current record.
- **S3.** Exercise `release/repin.py` through preparation and ceremony's
  existing disposable adapter. The operator card promises one record for
  the checked candidate and direct prompting only at signing.
- **S4.** Missing authority, wrong inputs or a missing terminal stop before
  signing. No automatic terminal-to-popup switch or legacy record fallback.
- **S5.** The procedure addresses mistaken inputs and stale evidence. It
  relies on the operator's trusted host and cannot contain code running as
  that operator.

### Independent scientific check

N/A. No scientific result changes.

## Signals the change is wrong

The operator must assemble several temporary locations by hand, a verified
routine pin still triggers an unexplained stop, or either procedure accepts
a record from the wrong path or candidate.

## Scope delta

**Scope delta**: preserved.

## Assurance path

**Assurance path**: high-assurance. The proposal changes signing inputs and
the record trusted by the signing procedure.

## Review -- Codex (ordinary Reviewer) -- 2026-11-26

**Reviewed commit**: d2f7d6914918af15ce36e0f418dfcf2ae3bfd117
**Verdict**: ACCEPT

**Foundations**

1. **Should this happen as framed?** Yes. The summary makes the decision legible: one work folder and interpreter, predictable prompting, reviewed routine pins and one record location. These cover both Step 5 rows in `dev/PLANNING.md` while reserving activation for the reviewed transition.
2. **Best alternative.** Reuse the existing path arguments, reader evidence and direct terminal signing path as proposed. The runbook already prepares values, packets and reader inputs, and its transition records the three pin digests and net change. A new prompt program or indefinite record-path fallback would add continuing trust and operator work.
3. **What would show it wrong?** A routine reviewed pin still stopping without explanation, a stale or wrong-path record passing, or a signer starting without a usable terminal would defeat the outcome. The proposal requires disposable ceremony controls and a stub signer, while preserving actual authority changes and transition approval for the Maintainer.

**Rules weakened or lost?** None identified. The ordinary ceremony retains direct terminal prompting; `dev/rules/development-environment.md` limits the existing graphical prompt to baseline installation and manual tag signing. The reader and record-only commit remain required.

**Coverage and limits.** Static read of the committed proposal, Step 5 board, runbook preparation and prompting instructions, local signing guidance and reader-record code. Did not run tests, reproduce the remaining stop, sign, inspect every transition check or perform Security Review. Elapsed: unknown. Tokens: unknown.

## Review -- Codex Sol (Security Review) -- 2026-11-26

Reviewed commit: d2f7d6914918af15ce36e0f418dfcf2ae3bfd117

**Tier**: Security Review
**Findings**: raised
**Verdict**: REVISE

**Foundations**

1. **Should this happen as framed?** Yes once the proposal fixes the order of the record move and preserves proof for each pin commit. The reader's commit must name its sole parent and change only the fixed record path (`release/repin.py:2950`, `tests/_gate_preflight.py:3443`).
2. **Best alternative.** Reuse the verified launcher and the signer's terminal prompt. The driver rebuilds the signing environment and rechecks the launcher before that stage (`release/repin.py:3255`).
3. **What would show it wrong?** An ordinary run accepting an unrecorded intervening pin edit, a reader's commit touching both record paths, or a candidate-selected prompt receiving the passphrase (`release/repin.py:2596`, `release/repin.py:2955`, `tests/_gate_preflight.py:317`).

**Blocking.** In item 3 after “named lock and AST files,” insert: “Keep the existing single-parent, exact-path and exact-blob checks for each intervening pin commit. Final digest agreement does not excuse missing evidence, a mismatched stop record, or additional changed paths. A change to what decides signing authority still requires the reviewed transition.” The history check and owed-transaction check are separate (`release/repin.py:2596`, `release/repin.py:3191`).

In item 4 after “transition takes effect,” insert: “The old authorized procedure checks the transition reader's single-parent commit, which changes only the old record path. Keep the path-rule change and removal of the old tracked file out of that reader commit. Begin using the new path only under the newly signed procedure, in its own single-parent record-only commit. The authenticated procedure fixes the path. Test that each version refuses a record at the other path and refuses extra changed paths.”

**Rules weakened or lost?** The corrections preserve existing proof and approval. The direct prompt and the two existing pop-up paths retain their signer and authority.

**Coverage.** Static read of the committed proposal, prior move Decision, runbook, current pin and signing checks and layout gate. No signing, key access, tests, probes or ref changes. Elapsed and tokens: unknown.
