# Plan: Put Cairn's release work under dev/release

**Source proposal**: [Release folder move](../proposals/archive/2026-12-03-codex-co-locate-release-procedure.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-04
**Rules that apply**: dev/rules/conventions.md, dev/rules/protected-surfaces.md, dev/rules/certifying-runs.md

## Build summary

Give the release guide, tools and evidence one home while keeping pre-move release tags buildable.

## What exists

The active guide and release tools live under `release/`. The release index, policy, Consumer record and historical results already live under `dev/release/`. The ZIP builder reads its keep list from the selected tag's verified tree.

## The work

- After the lifecycle citation cleanup, move the six tracked entries under `release/` to `dev/release/`, keeping their names. This includes the guide, ZIP builder, publication and test-members checkers, security check and keep list. Move the existing certification-evidence directory as a unit beneath `dev/release/evidence/`. Move the three dated certification-run files and two dated secrets-scan reports directly into evidence. Keep the active Consumer record, version-support ledger and portable scan policy at their current paths.
- Update executable launch paths, imports, references, CI and container callers, test and security mappings, source allowlists and the release adapter's candidate path proofs. Preserve file modes and the bytes of measured reports. Rebase the moved certification-evidence README's relative link to the certifying-runs rules and check the other moved document links. Update the release index and affected promises. A compatibility entry needs an identified live caller and a retirement trigger.
- The relocated builder reads exactly one keep list from two fixed paths in the verified tag tree. Older tags use `release/keep.json` and moved tags use `dev/release/keep.json`. Refuse both or neither and preserve the existing checks for object kind, links, bounds, provenance and ZIP membership. Keep the actual signing and repin in the release procedure.

Proposed paths:
- `dev/release/keep.json`
- `dev/release/evidence/`

## Scope check

Preserves the accepted proposal. The follow-on root counting audit uses the settled layout.

## Shown working

Run the relocated public ZIP entry on one pre-move and one post-move tag fixture. Exercise tagged fixtures with both lists and with neither list to verify refusal. Compare archive members and entry points to the existing expected keep list, including the exclusion of Cairn's development tree. Use the existing native graph release fixture to verify controlled tool imports and refusal when a required tool sits outside the verified checkout. Trace launch paths from another working directory and verify changed links, roster and release-only paths. Use focused cases and keep release certification separate.

## Plan review -- Codex (Reviewer) -- 2026-12-04

The evidence move needs a link correction and the new refusal needs a negative check. I read the accepted proposal, plan, release tree and index, ZIP builder and native release reader at `09f0cfd66`. I did not run a release or tests.

1. **Preserve the evidence reader's link.** `dev/release/certification-evidence/README.md` links to `../../rules/certifying-runs.md`. Moving that directory one level deeper without changing its contents makes the link resolve under a nonexistent rules folder inside the release directory. Preserve the reports and measured evidence bytes, but rebase the index's link or provide another usable route; include the moved index in the link check. This reconciles the plan's byte-preservation and working-link requirements.
2. **Exercise the new keep-list refusal.** The plan adds a refusal when both tagged keep-list paths exist, but names only successful old and new tag fixtures and a wrong-tool-path refusal. `dev/agent_collaboration.md` under Review requires a new security check or change to what it accepts to refuse a planted bad input. Add a public ZIP-entry case with both keep lists in the verified tagged tree and assert refusal without an archive; also cover the missing-list case with an existing or focused check. Evidence: this plan's keep-list selection and `release/build_release_zip.py`'s `_release_inputs`.

**Foundations**:

1. **What already exists?** The ZIP builder already reads and validates the list in the tagged tree; the native release adapter checks committed tool paths before importing them.
2. **Is the arc complete?** The move map identifies active records, evidence and both tagged list locations. The moved index and negative selection case above need explicit handling.
3. **Is there a simpler set of changes?** Reuse the existing builder and release fixtures with two fixed list paths; I found no smaller way to keep old tags buildable while refusing ambiguity.
