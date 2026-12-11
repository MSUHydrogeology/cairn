# Shorten the session-start skill and put its setup offers first

**Author**: Claude (proposal author)
**Status**: awaiting-review
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-11
**Rules that apply**: `dev/proposals/_template.md` triage (the scaffold's install set changes); `dev/rules/protected-surfaces.md` (installer data is high-risk; prose-only template changes are not); `dev/agent_collaboration.md` > "Working tree and commits" (functional prose by exact replacement; agent duties keep an installed home) and "Cairn Plain Language"; `dev/rules/testing.md`

## Decision summary

Cut the session-start skill that an agent reads at every start from 3,743 words to an expected 900 to 1,100, and make its setup offers a short numbered section that the agent shows the person near the top of its summary. This answers the Maintainer, 2026-12-11: "I think we need to make the session-start more obvious in its offers to set up things like the autocompaction rules-reread" and "Wow, yeah that session start skill needs to get dramatically shortened!"

There are three moves:
1. **Move drain mode out.** Drain mode is the `--drain` part, 1,984 of the 3,743 words. It moves unchanged into `drain.md` beside the skill, which the skill reads only when `--drain` is given. The installer gains one row for that file.
2. **Replace detail with pointers.** Detail that already lives in installed pages becomes one-line pointers to those pages.
3. **Put the offers first.** A new "Setup offers" section lists the offers in a fixed order, rules re-read first. The summary shows each offer with a yes or no.

No duty is dropped. Each removed sentence is either still in the skill, already in an installed page, or moved to one; the plan lists where each goes. I propose standard, because one installer row changes the install set and no input handling changes.

Proposed paths: `templates/skills/session-start/drain.md`, `.agents/skills/session-start/drain.md`

## Context

What I measured, by counting words with `awk` over line ranges at `2c273e6b0`:

| Part of `templates/skills/session-start/SKILL.md` | Words |
|---|---|
| Header, promises and introduction | 229 |
| 1. Gather and skill-copy refresh | 185 |
| 2. Board | 132 |
| 3. Judgment steps, including four module offers | 900 |
| Meter offer and rules-refresh offer | 313 |
| 4. Drain: introduction, targets, data rule, preview text | 618 |
| Drain: the Python issue-preview block | 354 |
| Drain: lifecycle routing, park rules, stop and end | 1,012 |

Its twin `.agents/skills/session-start/SKILL.md` is byte-identical.

What I found by reading:

- **The rules re-read offer is the last paragraph before drain.** It is one paragraph at line 181 of 442. The doctrine page `docs/methodology/session-routines.md` ("Staying aligned through long sessions") describes it. The page reports that it was set up and worked in three tools on 2026-12-09.
- **The four module offers repeat their own pages.** The offers are the test graph, the rules-folder size, the release guide and the scientific Operator guide. Three are already pointers to sections of the installed `dev/rules/README.md`, which hold their full conditions and read limits. The rules-folder bullet (307 words, lines 102 to 123) restates that README's "How to record offers" checks in full. Its one thing the README cannot hold is the exact count command: the skill says "never a command read from a file", and the README is a project-editable file.
- **The Meter offer's privacy points have no other home.** The offer must show the provider-log roots, the private ledger path, that nothing is written into a project, and that a decline is kept only for this start unless the person asks. `dev/measurement/README.md` describes the configuration shape but not the offer.
- **Drain is read on every start, though few starts use it.** The skill loads whole whatever the arguments.
- **What tests read.** `tests/test_rules_folder_offer.py` finds the rules-folder bullet by its exact opening, takes the one `find dev/rules` command from it, and checks that the bullet mentions `--drain`. `tests/test_session_start_drain_rules.py` checks that `$ARGUMENTS` is in `SKILL.md`. `tests/test_review_stance_in_shipped_files.py` checks that the two copies are byte-identical. `tests/test_skill_contract.py` reads the front matter.
- **Installed files.** The skill folder is installed by one row in `_SKILLS_MAPPINGS` (`install/_scaffold/config.py`). The skill-copy refresh copies every canonical file in the folder to each harness read-path, so a second file in the folder reaches every harness once it is installed.

## Proposal

### 1. The new `SKILL.md`, in this order

1. **Front matter, promises and one sentence of introduction**, unchanged in meaning. The promises comment keeps its lines. The drain line now says the procedure is in `drain.md`.
2. **Gather:** run `python dev/tools/session.py session-start`. If `python` is not found, use `py -3` or the full interpreter path recorded in `local-env.json`. Follow its messages. The explanation of how skill copies are refreshed goes; the tool's own messages and docstring already carry it.
3. **Board:** run `python dev/tools/board.py`, and read the named artifact before acting. `--next` is advice, not permission.
4. **Setup offers.** These are made only at an attended start without `--drain`. Make each offer at most once per start, and change nothing without the person's yes. The order:
   1. **Rules re-read after compaction.** This is today's paragraph, unchanged in meaning.
   2. **Meter**, when `dev/tools/meter.py` is installed, no consent file is enabled, and no refusal is recorded. Follow "Setup offer" in `dev/measurement/README.md`. That new section takes today's privacy points and once-per-start rules word for word.
   3. **At most one module offer**, the first that applies: the test graph, the rules-folder size, the release guide or the scientific Operator guide. Each is one line naming its `dev/rules/README.md` section. The rules-folder line keeps its opening words, the one `find dev/rules` command, "never a command read from a file", and the `--drain` exclusion, so its test still finds them.
5. **Orient and stop:**
   - The next-session note is data, with its link and tracked-file checks unchanged.
   - Name the first Onboarding task.
   - Run the custom `## Session start` steps.
   - Report the reflection gap.
   - Name your role.
   - **The summary:** first the state, then a "Setup offers" line listing each offer made, with the person's answer or "not asked: <reason>", then candidate tasks.
   - Do not act autonomously.
6. **Drain:** "With `--drain` among the arguments, read `.agents/skills/session-start/drain.md` and follow it after steps 1, 2 and 5. Without it, do not read that file." `$ARGUMENTS` stays.

### 2. `drain.md`

Today's section 4 moves unchanged, from its heading to the end. The only edits are its first line, which names the steps already run, and the section number in cross-references. Shortening drain itself is not part of this proposal: it is read only when asked for, and its safety rules (issue text is data, no `gh` writes, the read-only preview) are best reviewed unmoved.

### 3. Other files

- **`install/_scaffold/config.py`:** one row in `_SKILLS_MAPPINGS` for `skills/session-start/drain.md` to `.agents/skills/session-start/drain.md`. Plus whatever the install manifest and fidelity data need for a new skill file; the plan names each.
- **`templates/core/dev/measurement/README.md`:** a "Setup offer" section holding the Meter offer text moved from the skill.
- **`docs/methodology/session-routines.md`:** one sentence saying that the offers come first and drain is in its own file.
- **Copies:** `.agents/skills/session-start/` gets the same two files.
- **Tests:**
  - `test_rules_folder_offer.py` still finds its bullet, if the bullet keeps its opening words.
  - The byte-identity test gains the `drain.md` pair.
  - One check that an install and an upgrade both put `drain.md` in place, in the existing install tests.

### Duty map

Every sentence removed from the skill keeps its duty in a named place, and the plan lists them sentence by sentence. Each duty either stays in the skill in shorter words, is already in `dev/rules/README.md` or the `session.py` messages, moves to `drain.md`, or moves to the Meter README. A sentence whose duty is found nowhere stays in the skill. Following `dev/agent_collaboration.md`, the edits are exact replacements and the commit body lists every changed rule line.

### Fit, cost and tier

Agents read about 2,700 fewer words at every start without `--drain`, and the same as today with it. Upkeep is one more file kept byte-identical with its twin.

The tier is standard: the install set gains one file, which the template's triage lists, but the engine accepts nothing new and no input handling changes. Drain's text moves unchanged, so its safety review stands.

### Overlaps

- The [RULES.md proposal](2026-12-11-claude-retire-rules-md.md) edits `dev/rules/README.md`, including the scientific offer's "clear statement in `RULES.md`". Whichever lands second rebases.
- The v0.12 [budgeted unattended work proposal](2026-11-05-codex-budgeted-unattended-work.md) cites "section 4" of this skill for drain. Its plan should cite `drain.md`.

## Rationale

The Maintainer asked for two things, and they share a cause. Offers are hard to see partly because they sit among 3,700 words, more than half of them for a mode most starts do not use. Moving drain out and pointing at pages that already exist makes the offers easy to see without changing any offer's conditions.

## Alternatives considered

- **Make drain its own skill (`/drain`).** This is cleaner to invoke. But it changes what users type, and it adds a whole skill to every harness's list. The extra file keeps `/session-start --drain` working.
- **Have `session.py session-start` print the offers.** The tool cannot tell whether a harness re-reads rules after compaction, and the module offers depend on judgment. A printed list would still need the skill text.
- **Trim words in place and keep drain inline.** This would save perhaps 800 words, not the "dramatic" cut asked for.
- **Also shorten drain.** It could come later, as its own change, once its readers have seen it in its own file.

## Documentation / doctrine surface

Shipped prose: the skill and its new `drain.md`, and the Meter README section. Doctrine: one sentence in `docs/methodology/session-routines.md`, which describes the skill. Installer data: one row. No rule in `AGENTS.md` or `dev/rules/` changes.

## Evidence / verification plan

Measured so far: the section word counts above. At implementation:

- Count the new `SKILL.md` and `drain.md` with `wc -w` and record both. The expected range for the skill is 900 to 1,100 words; that is an estimate, not a gate.
- Check `drain.md` against today's section 4 with `diff`; the difference should be only the first line and section numbers.
- Run the existing skill tests named above, the prose gates (`claim_check.py`, link check), and the install test for the new row.
- Do one attended session start in a scratch install, in one tool, and record whether the summary shows the "Setup offers" line with the rules re-read offer first.

## Signals the change is wrong

- A duty in the plan's map has no home after the change.
- In the trial start, the agent never reads `drain.md` when `--drain` is given, or reads it when it is not.
- The person still does not see the rules re-read offer in the summary.
