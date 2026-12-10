# Keep the compaction trial evidence in the deliberation record

**Author**: Codex (Strategy)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: none (light has no plan)
**Opened**: 2026-12-10
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

## Decision summary

Keep the date and outcome of the three compaction trials in the published session routines, and preserve the names and source in this proposal's evidence section.

## Evidence

On 2026-12-09, Anthony Kendall recorded in `beee69b6b5` that the session-start skill ran and that the rule refresh was set up and worked in Claude Code, Antigravity and Codex. The commit quotes the Maintainer saying “Codex works now” and “session start works great on all three.” This is an attestation of the trials. I checked the committed record and did not repeat the three trials. [Accepted session-start proposal](archive/2026-12-09-claude-offer-a-rules-refresh-after-compaction.md)

The neutrality check reports three failures at `docs/methodology/session-routines.md:105`, one for each tool name. That paragraph describes the trial. The instructions above it already ask each harness to use its own local setup. [Published passage](../../docs/methodology/session-routines.md#staying-aligned-through-long-sessions--the-rules-refresh)

## Proposal

Replace just the trial paragraph with this wording.

> Tried on 2026-12-09: the session-start skill ran and the rule refresh worked in three harnesses, each using its own setup.

Keep the named evidence above in the deliberation record when this proposal archives. The change is in the published methodology, which requires a proposal. Light fits the single factual paragraph. The instruction to offer a local, uncommitted setup retains its current wording and evidence. The existing neutrality check retains its current rules.

## Alternatives considered

Removing the trial paragraph would discard the public evidence that Cairn's guidance had worked in multiple harnesses. Exempting the names would let vendor names remain in the published account when readers only need the dated outcome.

## Verification

Run the claim, link, snippet and vendor-neutrality checks. Inspect the prose diff to confirm that the only edit to the published file is the trial paragraph and that the dated evidence here still names the same three harnesses. The gate already reports the three offending words. A new test or a config change would add no evidence about this prose edit.
