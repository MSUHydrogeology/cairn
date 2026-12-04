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
- Update executable launch paths, imports, references, CI and container callers, test and security mappings, source allowlists and the release adapter's candidate path proofs. Preserve file modes and evidence contents. Update the release index and affected promises. A compatibility entry needs an identified live caller and a retirement trigger.
- The relocated builder reads exactly one keep list from two fixed paths in the verified tag tree. Older tags use `release/keep.json` and moved tags use `dev/release/keep.json`. Refuse both or neither and preserve the existing checks for object kind, links, bounds, provenance and ZIP membership. Keep the actual signing and repin in the release procedure.

Proposed paths:
- `dev/release/keep.json`
- `dev/release/evidence/`

## Scope check

Preserves the accepted proposal. The follow-on root counting audit uses the settled layout.

## Shown working

Run the relocated public ZIP entry on one pre-move and one post-move tag fixture. Compare archive members and entry points to the existing expected keep list, including the exclusion of Cairn's development tree. Use the existing native graph release fixture to verify controlled tool imports and refusal when a required tool sits outside the verified checkout. Trace launch paths from another working directory and verify changed links, roster and release-only paths. Use focused cases and keep release certification separate.
