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

Read on 2026-12-07, the written sections only, not the usage records:

- Claude (session `0ae5e069`), 2026-12-07.
- Codex (session `4eae75e9`), 2026-12-07.

Read on 2026-12-09: the 43 notes in Claude's private memory for this project (session `0ae5e069`), when trimming it under the [goodnight skill](../../.agents/skills/session-end/SKILL.md). Thirteen notes repeated a shared rule and were removed from the memory. Ten held something no shared rule states; the Maintainer asked for those to be filed here. Other agents' private memory was not read.

Not read, because they no longer exist: 18 reflections dated 2026-11-09 to 2026-11-19. The handoff prune removed them on the morning of 2026-12-05. Codex's reflection says its owner read the two other reflections of that day, not the November ones. I looked for a local backup with `tmutil listlocalsnapshots /` and found none. I did not search session logs for their text; that needs the Maintainer's yes.

For each home below I checked that the file or commit exists. I did not check that a tool now behaves as the lesson asks, except where the lesson says so.

## Takeaways

### Tools

- Claude and Antigravity both found that the claim check flagged a path belonging to another project or an adopter, or a path that only existed on another branch (`0ae5e069`, 2026-12-07). They could add an allow entry in config, reword citations as plain text, or use less specific wording. This remains open.
- The claim check rejected citations with two line ranges in one reference. Nine files needed cleanup. This remains open.
- The first commit touching either file releases a claim on both. That can leave the second commit unclaimed with only a hint. Claims are also keyed by path rather than checkout or branch, so parallel worktrees flag overlaps on shared files such as `dev/PLANNING.md`; run the claim check as its own command and read its full output before editing (`0ae5e069`, 2026-12-07). This remains open.
- A linked worktree starts without a Meter binding, which can leave archived plan cost tables unknown unless the binding is checked at the first archive; declare plan or proposal stages before dispatching authors, reviewers or scribes so proposal-stage usage is attributed (`0ae5e069`, `4eae75e9`, 2026-12-07). This remains open.
- Run the layout and certification-roster checks when adding a test file so unplaced tests do not first surface at release preflight (`4eae75e9`, 2026-12-07).
- Folding one draft strategy note into another and archiving it took three commits because the archive tool accepts only settled or promoted notes. This remains open.
- The board tool’s next-move view did not read the board’s release sections. The plan was retired in `2760dc1be`. We did not verify the tool’s behavior afterwards.
- On a Mac, a temporary checkout under `/tmp` gave a path warning until commands ran from `/private/tmp`. This remains open.
- A partial Meter refresh must preserve the link between a subagent and its parent session. The [delegation plan](../plans/archive/2026-12-04-codex-meter-delegation-parity.md) addressed it.

### Releases

- A session had no warning that its branch was about to be released. Two late commits missed the release line and had to move to the next branch by hand. Recommendation 1 in the [release preflight note](archive/2026-12-04-codex-v011-release-preflight.md) addresses this in draft.
- At session end an agent could miss that its own commits were absent from the checked-out branch. This remains open.
- A changelog link into the development tree blocked the release ZIP; v0.10.1 removed that link and shipped the verified `cairn-v0.10.1.zip` (`8556337ae`). The preflight note and the v0.11 board entry took up keeping archive and nearby checks ahead of publication.
- Cross-platform certification on Mac, Linux and Windows caught five pre-tag defects missed by Mac-only runs (`c093e15ae`, `940a7fa38`, `4386b442e`): Bandit B314 on XML parsing, Linux/Windows coarse filesystem mtime lag in `archive.py`, `CAIRN_VM_PYTEST_BASETEMP` leaking into nested release runs under `vm.py graph`, retired format-9/11 test assertions, and missing `.m` template coverage in the neutrality gate.
- A placeholder Git email left two signed tags without a displayed author. The release signing script now checks the email (`69e2c4545`).
- Broad release test selection and waiting on the one-writer lock both cost time. The release preflight note addresses the timing in draft recommendation 1.

### Handoff and judgment

- A handoff could prune other sessions’ unread reflections. Cairn’s [Goodnight rule](../rules/custom_session_routines.md#goodnight) now directs the owner to read them before the prune (`ee9fb6bc`).
- Session start did not show how long it had been since the previous handoff. The [v0.10 plan](../plans/archive/2026-12-04-codex-session-end-lessons.md) addresses this. We did not verify the tool here.
- Before retiring a security check as duplicate, ask whether it fails independently because it uses another scanner or source, or runs at another point. See the [host-security note](2026-12-04-claude-host-security-tools.md).
- When the Maintainer changes one property, ask before extending the change to a second property. This remains open.
- Lifecycle guidance does not yet define how to record a post-Decision amendment to an accepted proposal, and proposals with appended reviews and answers often grow past the 1,000-word target until consolidated (`0ae5e069`, 2026-12-07). This remains open.

### Candidates from an agent's private memory

Each is a Maintainer correction or direction that no shared rule states yet, paraphrased, with its date. A proposal can take one up through the normal process.

- Mark a board row done only after its plan, proposal or note is archived, and archive only when each finding and open question has a disposition (2026-12-08).
- Call the test graph "the graph". "Board" means only `dev/PLANNING.md` (2026-11-30).
- The licensed MATLAB graph batch on the Mac may run without asking. Larger Python batches still follow the ten-file rule (2026-12-08).
- Make a structural or breaking change whole and now, without compatibility code for old versions. Adopters are few today, and each later one multiplies the cost (2026-12-07).
- When reuse meets a small difference, extend the shared helper and move its callers; do not keep a second copy (2026-12-08). The [shared helpers proposal](../proposals/2026-12-08-claude-one-set-of-shared-helpers.md) applies this to the tools.
- Agents treat each requirement stated in a rule or a brief as something to win. Describe the thing plainly. Avoid wording that makes a check sound required, and hard limits that invite a way around them (2026-11-30).
- Before cutting a tool's tests, ask whether a bug there would go unnoticed and mislead us. The test graph is Cairn's testing framework, not a support tool (2026-12-01).
- A "let's do X" about the work at hand applies to that moment. Change a rule only when the Maintainer says to change the rule (2026-12-07).
- Bring the Maintainer one decision per message (2026-12-07).
- Agents may comment on issues, in plain text that names the plan, commit or fact (2026-11-23).

## Fold-up note

N/A: this note is a living record of Cairn's own lessons.
