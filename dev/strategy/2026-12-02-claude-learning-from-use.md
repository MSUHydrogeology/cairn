# Learning from use: a session end each work day, and lessons that reach the rules

**Author**: Claude Opus 5.5 (Strategy)
**Model**: Claude Opus 5.5 (`claude-opus-5-5`)
**Date**: 2026-12-02
**Status**: draft
**Type**: product-strategy
**Surfaces this would feed**: v0.10 step 7 in [`dev/PLANNING.md`](../PLANNING.md); the session-start and session-end skills; `dev/reflections/README.md`; `dev/rules/working-agreements.md`; the Cairn Dashboard (step 6); the Consumer (step 1)

## Summary

Cairn learns when a lesson from one session reaches a file every later session reads. Today that rarely happens. Session ends are skipped for days, reflections are pruned unread, and many of the Maintainer's corrections live only in one agent's private memory. The recommendation has three parts. Make the daily session end cheap and prompted. Give lessons three routes into shared files: corrections, recurring mistakes, and a reflection on Cairn itself at every session end. Check that a lesson stopped the mistake, and let the Consumer remove rules that no longer earn their place. This is guidance and small changes to existing skills, with no new tool at first. It authorizes no work.

## The question

The Maintainer, 2026-12-02: "a more robust encouragement to use session end at the end of an actual work day, and more abilities for Cairn to 'learn' from its use."

## Method

Measured on 2026-12-02 at `c04162d6`. I took handoff dates from `git log --grep='^handoff' -i` in Cairn, LHM and modflow_tools, and counted Cairn's local reflection files. I counted the feedback memories in my own Claude Code memory folder for this project. I read the session-end skill, `dev/reflections/README.md`, `dev/rules/working-agreements.md` and the issue-capture module. Not done: I did not audit which private memories already have a repository rule, or read the adopters' reflections. Other harnesses' private memory was not visible to me.

## Findings

**1. The daily session end is skipped.**
- Cairn's last handoff commit is 2026-11-22, and 1,742 commits have landed since.
- LHM's and modflow_tools' last handoffs were 2026-11-13.
- Cairn has 18 reflections, dated 2026-11-09 to 2026-11-19, and none since, although work went on every day.

**2. The routine has friction.**
- The skill is "Manual only" and forbids running "from ordinary conversation". So an agent cannot even offer it when the person stops for the day.
- A full handoff is many steps: a reflection, a board scrub, a next-session note, custom steps, a smoke run, a handoff commit, and then a prune command handed to the Maintainer.
- On 2026-11-16 the prune stopped (exit 5) because the meter, a side tool, was failing.

**3. Lessons land in three places, and only one is shared.**
- **Reflections:** 17 of the 18 have a "what went wrong" section. The files are ignored by Git and pruned, and moving a lesson out of them is left to the handoff owner's judgment.
- **Working agreements** (`dev/rules/working-agreements.md`, 489 words, 13 rules): the Maintainer's dated words, read by every agent. This is the shared route.
- **Harness memory:** my Claude Code memory for this project holds 29 lessons from feedback, nearly all the Maintainer's corrections. Codex, Antigravity and the adopters' agents never see them. Some have since become repository rules: the ten-file approval is in `dev/rules/testing.md`. I have not checked the rest. The Claude wrapper itself says durable state belongs in the repository.

**4. The same mistake recurs after its lesson is written.** One example from my own memory: "a piped grep hid a hard flag and I committed past it (twice)" (2026-11-23), after the 2026-11-16 reflection had already recorded a commit past a claim-check flag. Nothing counts recurrences, so nobody can tell whether a lesson worked.

**5. Adopter lessons reach Cairn only when someone files them.** The route works when used: #62 to #92, #107 and #108 came from adopter agents. Nothing at an adopter's session end asks whether a problem belongs to Cairn.

## Options

1. **Do nothing.** Lessons stay private or are pruned.
2. **Prompts only.** Remind people to end sessions; leave lessons as they are.
3. **Prompts plus a learning loop in guidance (recommended).** Changes to existing skills and files, no new tool.
4. **A lesson-mining tool** that reads reflections and proposes rules. Later, if the guidance version shows the lessons are there and the routes are used.

## Recommendation

**1. Make the daily session end cheap and prompted.**
- **Reflection-only takes a minute.** A side tool's failure warns and never blocks the handoff.
- **Session start shows the gap,** for example "9 days and 1,742 commits since the last handoff; newest reflection 2026-11-19". The Dashboard shows the same.
- **An agent may offer the session end** when the person says they are stopping for the day. It still never runs it unasked.
- **One full handoff per project per day.** Every other session writes a reflection only.

**2. Three routes for a lesson into shared files.**
- **Corrections become working agreements the same day.** When the Maintainer corrects an agent, the agent proposes one working-agreement line carrying the dated quote, and adds it on the Maintainer's yes. Private memory keeps only personal preferences and the agent's own habits. Start with a one-time audit of each harness's existing memory against the repository.
- **A mistake seen twice becomes a fix.** Before pruning, the handoff owner copies each reflection's lessons into a short tracked lessons record: one line each, with the date, the lesson and where it went. If a lesson matches an earlier line, it becomes a proposed fix. The fix is a mechanical check where one fits, otherwise a rule written plainly.
- **Every session end also reflects on Cairn.** The reflection gains a fourth section, "How Cairn worked": what in Cairn's rules, skills or tools helped, got in the way, or was missing this session. The section is added to the skeleton that `dev/tools/session.py` writes (`_REFLECTION_SKELETON`), so every agent in every project sees it. In an adopter, a line there becomes a drafted issue for the person to review and file; the agent never files one itself. In Cairn, it goes into the lessons record like any other lesson. (Maintainer, 2026-12-02: "Session end should trigger a reflection on the Cairn level, as well".)

**3. Check that learning sticks.**
- The lessons record shows whether a lesson recurs after its fix. A recurrence means the fix did not work: try a check instead of a rule, or a plainer rule.
- Rules added this way face the Consumer like any other rule. Learning adds and the Consumer removes, so the rules improve without only growing.

**Order.** Session start showing the gap, the agent's offer and the "How Cairn worked" section come first: small changes to the two skills and the skeleton. The corrections route and the memory audit next, since that is where most lessons are now. Then the lessons record.

**Residual risk.**
- Every lesson can become a rule, which is the growth the v0.9 tightening fought. The bar is a second occurrence, and the Consumer is the counterweight.
- Reflections may hold private data; the lessons record carries only the lesson, never quoted content.

## Open questions

- Where the lessons record lives: `dev/measurement/`, or next to the working agreements in `dev/rules/`.
- How session start finds the last handoff in a project that uses another marker.
- Whether the audit of private memory should cover every harness's memory, or only the ones the Maintainer uses most.
- How many lessons a day's handoff can carry before the record itself needs pruning.
- Whether the Dashboard should show lesson recurrence alongside handoff gaps.

## Fold-up note

N/A: this note is about Cairn's own design; its adopter route is part of it.
