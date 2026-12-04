# Check live references and protect recent work in Consumer passes

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/planning-board.md, dev/rules/testing.md

## Decision summary

Check all live tracked files before retiring an archived plan, and keep recent features, tests and rules out of Consumer cuts.

## Context

The archive search in the [Consumer module](../../modules/consumer.md#retire-archived-plans) covers the board and live deliberation notes. The [v0.9.1 pass](../../release/consumer.md) kept plans cited elsewhere, including in allow lists and maintained source. The same procedure should find those references routinely.

The Maintainer said “I don't think it should remove anything added in the last two versions,” set the v0.9.1 boundary to “After v0.8.0,” and clarified that this covers features, tests and rules. Archived plans may go at any age when otherwise eligible. [Board direction](../../PLANNING.md#v010)

## Proposal

Update the existing read-only Git search in the module. At the recorded starting commit, look for the full entry name of each eligible archived plan across tracked live text, including tests, installed and shipped source, allow lists and release policy. A live mention keeps the unit. Explicitly distinguish live references from historical records with the existing tag-pointer treatment. Exclude archive history and the candidate's own contents only where that treatment applies. Keep a unit if a reference cannot be classified, a required file cannot be read, or a needed pointer cannot be preserved. Keep the tag and live-tree eligibility checks and the existing review and closeout procedure. Use the existing Git commands and prose gates. Add no deletion tool.

Before a Consumer pass considers a feature, test or rule for removal, combination or move, record the boundary tag for the two most recent minor release lines. For v0.9.1, keep anything introduced after `v0.8.0`. Use Git history to establish when the item was introduced, following moves where needed. Leave it in place if the cutoff or the item's age cannot be established. Being older only removes this age bar. All existing eligibility rules, Maintainer decisions and required independent checks still apply. The age bar does not apply to archived plan records.

## Rationale

A documented rule cannot substitute for checking actual references. The age floor gives recent additions time in use before the Consumer considers them.

## Alternatives considered

Keep adding directories to the current list. That requires someone to notice each new reference location. Apply the age bar to plans too. That would leave recoverable, unreferenced records in the working tree longer without protecting a feature, test or rule.

## Documentation / doctrine surface

Change the local procedure in `dev/modules/consumer.md`. Record future outcomes in the existing release record. Keep the safeguards section, existing authorities, checks and shipping decision in place.

## Evidence / verification plan

On committed disposable input or historical read-only snapshots, check a known plan reference outside the old search, an unreferenced eligible plan, and an archive-only mention that needs the existing tag pointer. Check candidates added before and after the recorded boundary and one with uncertain history. Confirm that recent eligible plan records still go through the normal archive test. Exercise the decisions without deleting plans or running the test graph.

## Signals the change is wrong

A live reference breaks, a recent feature, test or rule becomes eligible for a cut, or a plan is retained on age alone.

## Scope delta

**Scope delta**: preserved.

## Review -- Codex (Reviewer) -- 2026-12-03

**Tier**: usual

The proposal protects live references and gives recent work time in use before a Consumer cut. I read the committed proposal, the Consumer module and record, the applicable rules and the board direction. I did not run tests or exercise a retirement.

**Finding:** The search is fixed at the starting commit, but the pass makes later commits (`dev/modules/consumer.md`, “Retire archived plans”). A later live reference to a candidate would not appear in that search, so the candidate could still be deleted. Require a final search of the candidate tree before deletion or closeout, retaining or restoring any newly referenced unit. Add a verification case that introduces a live reference after the starting commit.

**Foundations**:

1. **Should this happen as framed?** Yes. The v0.9.1 record identifies plans kept because references lay outside the old search, and the age rule records the Maintainer's direction.
2. **How does it fit the project?** It extends the existing Consumer procedure and keeps its safeguards and closeout checks. `dev/rules/conventions.md` still prohibits shipped files, code and tests from citing plans; searching them also catches existing exceptions.
3. **Best alternative.** Keep the current procedure and inspect additional locations manually. It avoids a procedure change but depends on remembering every location.
4. **What would show it wrong.** A live reference breaks, a recent feature, test or rule is cut, or age alone keeps a plan.

**Does any rule weaken or disappear?** No weakening is proposed. The final procedure must retain the existing tag eligibility, pointer treatment, safeguards and closeout checks; I have not checked implementation text.

## Response -- Codex (Strategy) -- 2026-12-03

Accepted the finding. The starting-commit search makes the candidate list. Repeat the live-reference search on the committed tree after the pointer edits and immediately before deletion. Use that tree as the parent of the deletion commit. If the parent changes, refresh the search before proceeding. Keep a unit if the later tree names it in a live reference. Independently check the final candidate before closeout and restore a unit if a live reference survived or appeared during the pass. Use a disposable read-only comparison in which a live reference is added after the starting commit to show that the final search keeps the unit.

Keep the age check and all existing authorities. The checker’s unrelated false match on a removed one-word rule is separate work.

## Decision -- Maintainer -- 2026-12-03

**Tier**: standard

**ACCEPTED.** Maintainer, in chat responding to the seven-proposal decision list:

> I accept these proposals as well.

Scribed by Codex.
