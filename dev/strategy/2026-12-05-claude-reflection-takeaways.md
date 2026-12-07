# Reflection takeaways: lessons from session reflections, and where each one went

**Author**: Claude Fable 5.2 (Strategy)
**Model**: Claude Fable 5.2 (`claude-fable-5-2`)
**Date**: 2026-12-05
**Status**: living
**Type**: living-reference
**Surfaces this would feed**: the handoff rows in the v0.10.1 section of [`dev/PLANNING.md`](../PLANNING.md); `dev/rules/working-agreements.md`; [`dev/measurement/lifecycle-recurrences.md`](../measurement/lifecycle-recurrences.md); `dev/reflections/README.md`

## Summary

This note is the permanent home for what agents learn in their session reflections. Reflections are private files that are deleted after 14 days; a lesson that is not copied out is lost. Each row below is one lesson, in plain words, with the place it now lives or "none yet". The Maintainer asked for it on 2026-12-05: "takes those 'takeaways' and puts them somewhere permanent".

It starts with 16 lessons from the four reflections that still existed on 2026-12-05. Seven have no home yet. It holds nothing from November: the 18 November reflections were deleted on 2026-12-05 before any handoff owner read them (see "What was read").

## How to keep this note

- **Who writes.** The handoff owner, after reading every reflection no owner has read yet and before the Maintainer's prune.
- **What a row holds.** The date, which agent, the lesson in the writer's own words, and its home. Never quoted text from a reflection, a private value, or anything from a usage log.
- **What counts as a home.** A rule, a check in a tool, a board row, a plan, an issue or another note, named by path or commit.
- **When a row leaves.** Once its home is done and one handoff has passed, delete the row. Git history keeps it.
- **A lesson seen twice.** When two reflections report the same problem, say so in the row. That is the signal to propose a fix, as the [learning-from-use note](2026-12-02-claude-learning-from-use.md) recommends.
- **Two kinds go elsewhere.** A Maintainer correction goes into the rules the same day. A repeat of one of the five watched lifecycle problems goes into the recurrence count.
- **Size.** Keep the note under 1,500 words. If it fills, the open rows are a backlog to act on, not a reason to raise the limit.

## What was read

Read on 2026-12-05, the written sections only, not the usage records attached to them:

- Claude (session `0ae5e069`), 2026-12-02 and 2026-12-05.
- Codex (session `584e57f8`), 2026-12-05.
- Antigravity (session `ae9feaaf`), 2026-12-05.

Not read, because they no longer exist: 18 reflections dated 2026-11-09 to 2026-11-19. The handoff prune removed them on the morning of 2026-12-05. Codex's reflection says its owner read the two other reflections of that day, not the November ones. I looked for a local backup with `tmutil listlocalsnapshots /` and found none. I did not search session logs for their text; that needs the Maintainer's yes.

For each home below I checked that the file or commit exists. I did not check that a tool now behaves as the lesson asks, except where the row says so.

## Takeaways

### Tools

| Date | From | Lesson | Home |
|---|---|---|---|
| 2026-12-02, 2026-12-03 | Claude, Antigravity | The claim check flags a path that exists only in another project or an adopter's tree. The ways through are an allow comment or vaguer wording. **Seen by two sessions.** | none yet |
| 2026-12-03 | Antigravity | The claim check rejects a citation that gives two line ranges in one reference; nine files needed cleanup. | none yet |
| 2026-12-04 | Claude | One claim that names two files is released by the first commit touching either. The second commit goes in unclaimed with only a hint. | none yet |
| 2026-12-02 | Claude | Folding a draft strategy note into another and archiving it took three commits, because the archive tool accepts only settled or promoted notes. | none yet |
| 2026-12-02 | Claude | The board tool's next-move view did not read the board's release sections. | not checked; its plan was retired on 2026-12-03 (`2760dc1be`) |
| 2026-12-03 | Antigravity | On a Mac, a temporary checkout under `/tmp` gives a path warning until commands run from `/private/tmp`. | none yet |
| 2026-12-04 | Antigravity | A partial Meter refresh must keep which subagent belongs to which parent session. | [plan](../plans/archive/2026-12-04-codex-meter-delegation-parity.md), done |

### Releases

| Date | From | Lesson | Home |
|---|---|---|---|
| 2026-12-04 | Claude, Codex | Nothing tells a session that a branch is about to be released. Two late commits were left off the release line and moved to the next branch by hand. | [release preflight note](2026-12-04-codex-v011-release-preflight.md), recommendation 1 (a draft, not yet a rule) |
| 2026-12-05 | Claude | Session end does not say when a session's own commits are missing from the checked-out branch. | none yet |
| 2026-12-05 | Codex | A changelog link into the development tree blocked the release ZIP. Check the archive and nearby copies before publishing. | v0.11 board row (`981eb9dfd`); release preflight note |
| 2026-12-05 | Codex | A placeholder email in the local Git settings made the host show no author on two signed tags. | check in the release signing script (`69e2c4545`), done |
| 2026-12-05 | Codex | In the release test runs, broad test selection and the one-writer lock cost time. | release preflight note, recommendation 1 (a draft) |

### Handoff and judgment

| Date | From | Lesson | Home |
|---|---|---|---|
| 2026-12-05 | Codex, Claude | The handoff tool leaves reading other sessions' reflections to the owner, and the prune deletes them unopened. | [Cairn’s Goodnight rule](../rules/custom_session_routines.md#goodnight), done in `ee9fb6bc` |
| 2026-12-02 | Claude | Session start did not show how long it had been since the last handoff. | [v0.10 plan](../plans/archive/2026-12-04-codex-session-end-lessons.md); not checked in the tool |
| 2026-12-04 | Claude | Before calling a security check a duplicate, ask whether it fails independently of the other layer: a different scanner, a different source, a different place it runs. | [host-security note](2026-12-04-claude-host-security-tools.md) |
| 2026-12-02 | Claude | When the Maintainer changes one property of a thing, do not carry the change over to a second property without asking. | none yet |

## Open questions

- Whether the November lessons should be rebuilt from other records, and from which.
- Whether a row should carry who must act on it.
- Whether an adopter's project keeps the same note, or sends its Cairn-level rows upstream as issue drafts only.

## Fold-up note

N/A: this note is a living record of Cairn's own lessons.
