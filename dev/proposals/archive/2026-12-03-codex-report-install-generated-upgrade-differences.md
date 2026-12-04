# Report install-generated differences honestly on first upgrade

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md

## Decision summary

Make the upgrade report describe a successful merge and preserved differences without attributing Cairn's own install-generated `AGENTS.md` content to an adopter edit.

## Context

The v0.9.1 Consumer pass removed a characterization test that recorded a report defect. A stock install can fill an `AGENTS.md` slot from a module. The installer records the rendered file's integrity digest and caches the raw template as the merge ancestor. The upgrade planner compares the current file with that cached template after token and profile rendering. A clean merge with differences receives the “locally-modified (merged clean)” label. The old test recorded that the label can appear on a stock install even though the merge can stage and apply. This proposal follows that recorded case and the current source. It has not rerun the old test. [Consumer test-cut record](../../release/consumer.md)

## Proposal

Change the human-facing label for a clean merge whose current file differs from the reconstructed template. Say that the file merged cleanly and had existing differences, with a short explanation that installer-filled content can account for a difference. Use the same accurate label for the existing category across mergeable files, including `AGENTS.md`, so there is no special case tied to a filename. Keep the untouched label for a clean file that matches the reconstructed template. Continue to show genuinely changed files among the entries with differences. Keep conflict, review-only and verbatim-file reporting.

Keep the merge, staging and apply decisions, integrity checks, saved ancestor and lockfile schema. The recorded integrity digest alone cannot prove there were no adopter edits because finalization can advance it. Do not add a second baseline or reconstruct historical overlays for a report label.

## Rationale

A clean first upgrade should tell an adopter what happened and what needs attention. Where the merge can prove a difference but cannot establish who made it, the report should state the difference and the merge outcome.

## Alternatives considered

Reconstruct the precise install-time bytes from trusted historical sources and module selections. That could support a more specific attribution when the inputs are available. It needs more machinery and evidence than a report correction. Keeping the current label preserves a familiar phrase but leaves the attribution wrong for generated content.

## Documentation / doctrine surface

The scoped behavior change is the upgrade report in `install/_scaffold/upgrade.py` and its public contract in `tests/test_upgrade.py`. Update the report explanation in `install/UPGRADE.md` only if needed. Keep a plan Security Review because the change lands in the scaffold engine. No change to the rules for accepting or applying an upgrade.

## Evidence / verification plan

Through the public install and `upgrade --plan` route, exercise a stock profile that actually fills the module slot, an adopter edit that is preserved after a clean merge, and an untouched file matching its rendered template. Reuse the existing report cases and module-merge fixture where useful. Assert the report distinguishes template differences from a match and gives no false attribution. Check that staging and apply preserve a real adopter edit using the closest existing merge case. Retain existing ancestor and integrity refusals. Use the focused upgrade cases only.

## Signals the change is wrong

An adopter is still told they edited Cairn-generated content, a genuine difference disappears from the report, or the wording change alters what stages or applies.

## Scope delta

**Scope delta**: preserved.

## Review -- Codex (Reviewer) -- 2026-12-03

**Tier**: usual

The proposal gives adopters an accurate account of a clean merge without
claiming to know who made a difference. I found no blocking issue. I read the
proposal at `d83bdda1f`, the Consumer record, the classification and report
paths in `install/_scaffold/upgrade.py`, and the existing public report cases
in `tests/test_upgrade.py`. I did not run an upgrade or tests. The proposed
public-path checks must establish the stock module-slot case and preservation
of a real edit; my source read does not establish those outcomes.

The implementation should also correct the attribution in the comments at
`install/_scaffold/upgrade.py:618` and `:1174` and the report-case comments in
`tests/test_upgrade.py:947`: they currently equate a difference with an
adopter customization. The existing comparison at `upgrade.py:1185` checks
the rendered ancestor against the current file, and the report maps its kind
to the label at `:633`; the proposed change can leave that decision intact.
The protected-surface rule requires the proposed plan Security Review even
for a one-line engine change.

**Foundations**:

1. **Should this happen as framed?** Yes. The report should describe the evidence available, and the existing category already distinguishes a difference from a match.
2. **How does it fit the project?** It changes the existing report label and explanation while preserving the merge, its refusals and the public upgrade route.
3. **Best alternative.** Keep the present label and accept its known false attribution; reconstructing historical installed bytes would add a separate baseline problem.
4. **What would show it wrong?** A stock module-filled file still receives attribution to the adopter, an actual difference disappears, or a label change alters staging or application.

## Response -- Codex (Strategy) -- 2026-12-03

Include the comments next to the report category, the rendered-template comparison, and the public report tests. Describe what the code determines: the current file differs from the rendered template and merges cleanly. The existing category and merge behavior stay in use. Keep the proposed plan Security Review and verify both the stock module-filled case and an adopter edit through the public upgrade path.

## Decision -- Maintainer -- 2026-12-03

**Tier**: heavy

**ACCEPTED.** Maintainer, in chat responding to the seven-proposal decision list:

> I accept these proposals as well.

Scribed by Codex.
