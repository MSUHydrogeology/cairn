# Keep the compaction trial evidence in the deliberation record

**Author**: Codex (Strategy)
**Status**: rejected
**Proposed tier**: light
**Plan review**: none (light has no plan)
**Opened**: 2026-12-10
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

## Decision summary

Keep the three tool names with the dated trial result in the published session guide. The Maintainer chose the existing single-line neutrality exception for this factual account.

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

## Review -- Codex (independent proposal reviewer) -- 2026-12-10

**Tier**: usual, light (reviewed `3d2db7819`).

**No findings.** The wording preserves the date, the reported success of the skill and refresh in three tools, and the use of each tool's own setup. The names and the Maintainer's account match commit `beee69b6b5`. On a separate copy of `3d2db7819`, `python -B tests/quality_gate.py --sub neutrality` reported exactly three failures, all on the trial paragraph at `docs/methodology/session-routines.md:105` (Python 3.12.9). I did not repeat the tool trials or run checks against an implemented edit.

**Foundations**

1. **Should this happen as framed?** Yes. The published paragraph can report the result in tool-neutral language, and this proposal records which tools were tried and where the report came from.
2. **How does it fit the project?** The existing instructions already leave setup to each tool. This edits one factual paragraph and uses the existing proposal archive to retain its source.
3. **Best alternative.** Deleting the paragraph would clear the same violations but remove the dated result from the published account. A gate exemption would keep the names in published prose.
4. **What would show it wrong?** A remaining neutrality finding, a change to the adjacent instructions, or loss of the named evidence or its source when this proposal archives.

**Does any rule weaken or disappear?** No. The proposed replacement covers only the trial report below the setup instructions.

## Decision -- Maintainer -- 2026-12-10

**Tier**: light

**REJECTED.** The proposal would have removed the names from the published passage. The Maintainer chose to keep them as evidence of where the code worked:

> This is, to me, an acceptable deviation from neutrality because it's a statement about how the code functions.
