# Put Cairn’s release procedure and records under dev/release

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/conventions.md, dev/rules/protected-surfaces.md

## Decision summary

Move Cairn’s release tools and guide into `dev/release/`, with past evidence in its own subfolder.

## Context

Release tools and procedures are in top-level `release/`. `dev/release/` already holds evidence and other records. The roadmap puts this move after lifecycle citations are cleaned up and records the v0.9.1 folder prerequisites as complete. [v0.10 roadmap](../PLANNING.md#v010)

[v0.9.1 root and Windows plan](../plans/archive/2026-12-02-root-function-and-windows-frictions.md).

## Proposal

Define one explicit move map for the two trees before editing. Put the active guide, driver and verification tools in `dev/release/`, and reports in a clearly named evidence subfolder. Update the one live entry for each script, plus imports, references, candidate path proofs, test and security mappings, CI and keep-list consumers. Keep any compatibility entry only if an actual consumer requires it and give it a retirement trigger. Check where the keep list and verification fixtures need to live so the adopter ZIP remains buildable and omits the development tree. Put any later signing or repin under the existing Maintainer-owned release procedure.

## Rationale

One release home makes it easier to find the procedure and its evidence. Moving release readers can change what the verification boundary admits, so this needs a reviewed plan.

## Alternatives considered

Keep the two folders and add a cross-link. That is cheaper now but leaves split ownership. Moving only documents would preserve a second working directory.

## Documentation / doctrine surface

The move changes local launch paths and protected release lookup. Preserve the independent checks, official release artifact contents and authority. This does not deliver the separate adopter release module.

## Evidence / verification plan

From a clean candidate fixture, exercise the relocated launch paths, one wrong-path refusal and the ZIP boundary. Compare the expected membership and entry points before and after. Check direct imports, links and the existing native path proof without a full certification run.

## Signals the change is wrong

The move changes the security decision, omits a required file from an archive, publishes local evidence or leaves a live command pointing to the old location.

## Scope delta

**Scope delta**: preserved.
