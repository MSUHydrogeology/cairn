# Reflection takeaways: lessons from session reflections, and where each one went

**Author**: Claude Fable 5.2 (Strategy)
**Model**: Claude Fable 5.2 (`claude-fable-5-2`)
**Date**: 2026-12-05
**Status**: living
**Type**: living-reference
**Surfaces this would feed**: [Goodnight](../rules/custom_session_routines.md#goodnight)

## Summary

Cairn keeps lasting lessons here after private reflections pass their 14-day retention period. Before pruning, the designated handoff owner reads outstanding written reflections and paraphrases what will help another session. Use a short paragraph or bullet. Add a link when a rule, plan or other existing record takes up the lesson. Keep reflection text, private details and usage records out of this note.

When a problem recurs, update the existing lesson. Useful examples can support a proposal through the normal review and Decision process. Take a Maintainer correction to the working agreements the same day. Keep this note under 1,500 words by folding together related lessons and pruning resolved material whose home is clear.

## What was read

Read on 2026-12-05, the written sections only, not the usage records attached to them:

- Claude (session `0ae5e069`), 2026-12-02 and 2026-12-05.
- Codex (session `584e57f8`), 2026-12-05.
- Antigravity (session `ae9feaaf`), 2026-12-05.

Not read, because they no longer exist: 18 reflections dated 2026-11-09 to 2026-11-19. The handoff prune removed them on the morning of 2026-12-05. Codex's reflection says its owner read the two other reflections of that day, not the November ones. I looked for a local backup with `tmutil listlocalsnapshots /` and found none. I did not search session logs for their text; that needs the Maintainer's yes.

For each home below I checked that the file or commit exists. I did not check that a tool now behaves as the lesson asks, except where the lesson says so.

## Takeaways

### Tools

- Claude and Antigravity both found that the claim check flagged a path belonging to another project or an adopter. They could add an allow comment or use less specific wording. This remains open.
- The claim check rejected citations with two line ranges in one reference. Nine files needed cleanup. This remains open.
- The first commit touching either file releases a claim on both. That can leave the second commit unclaimed with only a hint. This remains open.
- Folding one draft strategy note into another and archiving it took three commits because the archive tool accepts only settled or promoted notes. This remains open.
- The board tool’s next-move view did not read the board’s release sections. The plan was retired in `2760dc1be`. We did not verify the tool’s behavior afterwards.
- On a Mac, a temporary checkout under `/tmp` gave a path warning until commands ran from `/private/tmp`. This remains open.
- A partial Meter refresh must preserve the link between a subagent and its parent session. The [delegation plan](../plans/archive/2026-12-04-codex-meter-delegation-parity.md) addressed it.

### Releases

- A session had no warning that its branch was about to be released. Two late commits missed the release line and had to move to the next branch by hand. Recommendation 1 in the [release preflight note](2026-12-04-codex-v011-release-preflight.md) addresses this in draft.
- At session end an agent could miss that its own commits were absent from the checked-out branch. This remains open.
- A changelog link into the development tree blocked the release ZIP. Check the archive and nearby copies before publishing. The preflight note and the v0.11 board entry at `981eb9dfd` took up this lesson.
- A placeholder Git email left two signed tags without a displayed author. The release signing script now checks the email (`69e2c4545`).
- Broad release test selection and waiting on the one-writer lock both cost time. The release preflight note addresses the timing in draft recommendation 1.

### Handoff and judgment

- A handoff could prune other sessions’ unread reflections. Cairn’s [Goodnight rule](../rules/custom_session_routines.md#goodnight) now directs the owner to read them before the prune (`ee9fb6bc`).
- Session start did not show how long it had been since the previous handoff. The [v0.10 plan](../plans/archive/2026-12-04-codex-session-end-lessons.md) addresses this. We did not verify the tool here.
- Before retiring a security check as duplicate, ask whether it fails independently because it uses another scanner or source, or runs at another point. See the [host-security note](2026-12-04-claude-host-security-tools.md).
- When the Maintainer changes one property, ask before extending the change to a second property. This remains open.

## Fold-up note

N/A: this note is a living record of Cairn's own lessons.
