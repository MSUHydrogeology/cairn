# Plan: Refuse links in Cairn's own checkout

**Source proposal**: dev/proposals/archive/2026-11-24-terra-step3-tightening.md
**Status**: awaiting-plan-review (ordinary and Security reviewers)
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-11-25
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/verification.md

## Build summary

Make Cairn's existing layout check refuse tracked symlinks and local symlinks or Windows junctions.

The check covers ignored workspace entries too. It identifies the entry and leaves its removal to its owner.

## Source proposal

Item 2 accepts a blocking no-link rule for Cairn's own tracked tree and checkout, including Windows and a known legacy skill link whose ownership is unverified.

## Scope

Run the new checks in `tests/check_cairn.py` before layout validation opens template data. Reuse the guarded Git index reader already used by the layout check's link tooling. Flag every mode 120000 entry even when Git presents a plain file on disk. Independently inspect the tree with no-follow entry metadata, reject symbolic links and the Windows junction tag, and descend only ordinary directories. Skip only ordinary Git metadata at the repository root. Recheck descent entries without following them. Report an unreadable or incomplete check as a failure. Report escaped repository-relative entry names and never read or report their targets. Carry the rule and local command in Cairn's development rules, and update the release guide's existing layout check reference and source Promises.

Keep file-specific prose checks scoped to the named files. The whole layout check and its existing release invocation remain the enforcement points. Do not add an adopter gate or change archive materialization, signing or the portable sweeps. Preserve the existing legacy skill link and keep its owner action on the board. The skill copy migration and wrapper retirement are separate accepted outcomes.

**Reuse.** Reuse the existing Git index parser behind the link tool's release-boundary check. Reuse check_cairn's default whole-tree and explicit layout-only routes, and the release dispatcher's existing check_cairn leg.

### Documentation / doctrine surface

Cairn development rule and release explanation only, with the local link-remediation wait on the board.

## Sequence

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Add the index and checkout checks to the existing layout route and state the Cairn rule | Plan reviews | Blocking local and release layout check |
| C2 | Review once and run the focused controls | Ordinary and Security Code Reviews | Native evidence and board disposition |

## Acceptance criteria

- C1. A normal checkout can pass its current layout check. An index entry for a tracked symlink still fails when materialized as an ordinary file. A local symlink or Windows junction fails even if ignored. Its target remains untouched. An incomplete read is nonzero. The gate excludes root Git metadata and applies no exception for the known legacy skill link.
- C2. The release route already invoking the whole layout check gets the same failure. Portable index behavior is checked once on Mac. Platform-specific link handling is checked natively only where the platform needs separate evidence.

## Verification

Use `tests/test_check_cairn_content.py` for one changed public-check case with normal and redirect controls, using disposable fixtures. Check synthetic Git index mode 120000 with an ordinary materialized file. On macOS and Linux use a benign local symlink, and on native Windows a local junction with a benign target. Confirm the actual release dispatcher invokes this same entry. Run prose gates on the edited guidance. No test suite, live legacy link modification, or release ceremony.
