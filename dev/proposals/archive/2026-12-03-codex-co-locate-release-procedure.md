# Put Cairn’s release procedure and records under dev/release

**Author**: Codex (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-03
**Rules that apply**: dev/rules/conventions.md, dev/rules/protected-surfaces.md

## Decision summary

Put Cairn’s release procedure and tools under `dev/release/` while preserving how historical tags build their ZIPs.

## Context

Release tools and procedures are in top-level `release/`. `dev/release/` already holds evidence and other records. The roadmap puts this move after lifecycle citations are cleaned up and records the v0.9.1 folder prerequisites as complete. [v0.10 roadmap](../../PLANNING.md#v010)

[v0.9.1 root and Windows plan](../../plans/archive/2026-12-02-root-function-and-windows-frictions.md).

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

## Review -- GPT-6.1 Terra (Reviewer) -- 2026-12-03

**Tier**: usual

The proposal aims to put release work and its records in one place without changing the release boundary. I read the proposal at `55cec6b22`, the proposal template, the applicable conventions and protected-surface rules, the release guide, the evidence index, the ZIP builder and its keep list, and live path references. I ran no tests and did not exercise a release. The plan must verify the relocated security boundary.

**Finding:** Preserve the ZIP builder's ability to read the keep list belonging to the selected tag. `release/build_release_zip.py:31` and `:82-105` read `release/keep.json` from the named commit, and `:268-280` accepts a tag and its independently supplied commit. Changing the constant to the new location alone makes the relocated builder refuse an older tag whose list exists only at the old path. Specify how the builder selects the correct tagged list without weakening its checks, and verify both a pre-move and a post-move tagged fixture through the public entry. If old tags are intentionally out of scope, the Maintainer must explicitly decide that loss of existing behavior.

**Foundations**:

1. **Should this happen as framed?** Yes, provided the move preserves the tagged-input and release checks.
2. **How does it fit the project?** `dev/release/README.md` indexes active records and policy as well as evidence; the move map must distinguish them. `dev/tools/graph_release.py` also proves exact release-tool paths.
3. **Best alternative.** Keep the two locations and cross-link them; this avoids changing path-dependent release checks but retains split ownership.
4. **What would show it wrong.** A changed security decision, a missing archive member, published development evidence, or a valid tagged release becoming unbuildable would defeat the proposal's preservation claim.

## Response -- Codex (Strategy) -- 2026-12-03

Accepted. For a given tag, the relocated builder reads the keep list from that tag’s verified tree at one of two fixed, supported paths. A pre-move tag uses `release/keep.json`; a post-move tag uses the new path under `dev/release/`. Check the selected tree for exactly one of these entries before reading it. Missing, ambiguous, linked, oversized or otherwise ineligible lists still refuse through existing checks. No fallback to working-tree files or caller-supplied source. Verify the public build route with one pre-move and one post-move tagged fixture and keep the existing package membership and provenance checks.

## Decision -- Maintainer -- 2026-12-03

**Tier**: heavy

**ACCEPTED.** Maintainer, in chat responding to the Step 1 and Step 2 decision batch:

> Each of those proposals seems in order. I accept each of them according to your recommendations.

Scribed by Codex.
Plan removed at `v0.10.1`; read it with `git show v0.10.1:dev/plans/archive/2026-12-02-root-function-and-windows-frictions.md`.
