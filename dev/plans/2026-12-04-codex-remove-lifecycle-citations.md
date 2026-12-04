# Plan: Replace expired lifecycle citations

**Source proposal**: [Lifecycle citation cleanup](../proposals/archive/2026-12-03-codex-remove-lifecycle-citations.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-04
**Rules that apply**: dev/rules/conventions.md, dev/rules/testing.md

## Build summary

Replace old plan names and stage labels in shipped files and tests with the instructions and behavior that apply today.

## What exists

The installer manifest lists installed sources and the release keep list describes the ZIP. The layout check also discovers preset, optional and forge sources. The conventions already route lifecycle history to development records.

## The work

- Inventory the tracked sources selected by the actual installer and released keep list, plus `tests/`. Use their existing readers and verify the inventory finds the collaborative onboarding source and the release builder's retained example trees. Search for dated proposal, plan and strategy paths and prose labels such as Stage or Chunk. Keep the working list temporary.
- Patch only confirmed expired prose and comments. Point guides at the live rule, procedure or heading. Make tests describe the public behavior they check. Update byte-identical mirrors together. Preserve meaningful version labels, archive decisions, worked-example history and real provenance.
- For a machine-read marker, identifier, copied fixture or instruction whose meaning would change, retain it and record the reason briefly. Existing public promises, required checks and scope remain in force. Keep paths stable for this plan.

## Scope check

Preserves the accepted proposal. This cleanup clears the dependency for the release-folder move.

## Shown working

Show the search finds a known old plan link and a Stage label. Re-run the search after editing and classify any remaining active references. Compare Python ASTs across touched files, and inspect any changed docstring reader before treating it as prose. Run claim and link checks on changed prose and snippet checks for touched source-backed snippets. Verify mirror parity. Run a named test only if its executable expectation changes.

## Plan review -- Codex (Reviewer) -- 2026-12-04

Add the standing neutrality check to the verification plan. I read the accepted proposal, plan, conventions, verification rules, installer catalog and release keep-list reader at `09f0cfd66`. I checked that `tests/test_profile_grammar.py` supplies a known-positive Chunk label. I did not inventory all shipped sources or run checks.

1. **Include the neutrality gate.** The plan names claim, link and snippet checks for prose but omits neutrality. `dev/agent_collaboration.md` under Verification requires all four for prose-only work. Add the neutrality gate to Shown working and record its result with the other applicable checks.

**Foundations**:

1. **What already exists?** The installer catalog and release keep list identify shipped sources; the existing conventions identify the live rule for replacing lifecycle citations.
2. **Is the arc complete?** The plan covers the source inventory, mirrors, active exceptions and syntax comparison. The standing neutrality check above remains to be named.
3. **Is there a simpler set of changes?** Reuse the existing inventory readers and prose gates; no new scanner or permanent test is needed.
