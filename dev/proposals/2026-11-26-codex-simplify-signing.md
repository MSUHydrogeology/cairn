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
