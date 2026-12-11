# Shorten the session-start skill and put its setup offers first

**Author**: Claude (proposal author)
**Status**: accepted
**Tier**: heavy (Maintainer Decision, 2026-12-11)
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-11
**Rules that apply**: `dev/proposals/_template.md` triage (the scaffold's install set changes); `dev/rules/protected-surfaces.md` (installer data is high-risk; prose-only template changes are not); `dev/agent_collaboration.md` > "Working tree and commits" (functional prose by exact replacement; agent duties keep an installed home) and "Cairn Plain Language"; `dev/rules/testing.md`

## Decision summary

Cut the session-start skill that an agent reads at every start from 3,743 words to an expected 950 to 1,100. Make its setup offers a numbered list inside the orientation summary, which the person answers in their next message. This answers the Maintainer, 2026-12-11: "I think we need to make the session-start more obvious in its offers to set up things like the autocompaction rules-reread" and "Wow, yeah that session start skill needs to get dramatically shortened!"

There are three moves:
1. **Move drain mode out.** Drain mode is the `--drain` part, 1,984 of the 3,743 words. It moves into `drain.md` beside the skill, together with the three drain-only sentences that sit in today's step 3. With `--drain`, the skill reads `drain.md` right after the board, before any other step. The installer gains one row for that file.
2. **Replace detail with pointers.** Detail that already lives in installed pages becomes one-line pointers to those pages. The Meter disclosure list and the rules-folder command stay in the skill, because a project can edit those pages.
3. **Make the offers obvious.** The project's custom start steps run first, then the agent decides which offers apply. The summary shows them as a numbered list, rules re-read first, and the agent acts only on a yes.

No duty is dropped. The plan carries a sentence-by-sentence map of where each removed duty goes, and that map is checked at plan review. I propose standard, because one installer row changes the install set and no input handling changes. The review (REVISE, 6 findings and smaller items) is answered in the Response below. Accepted by the Maintainer on 2026-12-11 at heavy tier, because the installer rows for `drain.md` change the scaffold engine (see the Decision below).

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

- The [RULES.md proposal](../2026-12-11-claude-retire-rules-md.md) edits `dev/rules/README.md`, including the scientific offer's "clear statement in `RULES.md`". Whichever lands second rebases.
- The v0.12 [budgeted unattended work proposal](../2026-11-05-codex-budgeted-unattended-work.md) cites "section 4" of this skill for drain. Its plan should cite `drain.md`.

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

## Review -- Claude (Reviewer) -- 2026-12-11

**Tier**: usual (standard proposal, plan review Internal)

**Conclusion first.** The idea is sound and I would accept it with the changes below. Moving drain out is safe if every drain-only rule moves with it. Two such rules are still in the part that stays, and the proposal's step order breaks a rule the Meter offer depends on. One question about how the offers are shown needs an answer before a plan.

**What I checked, at `b1671660e`.**
- Word counts: `git show b1671660e:templates/skills/session-start/SKILL.md | wc -w` gives 3,743 words and 441 lines. The rows in the proposal's table add to 3,743, and the three drain rows add to 1,984. Both match. The rules re-read offer is at line 181, the last paragraph before section 4 (line 183).
- The twin `.agents/skills/session-start/SKILL.md` exists, and `ls` shows each folder holds only `SKILL.md`.
- The claim that a second file reaches every harness holds. `_source_files` in `dev/tools/_session/skill_copies.py` (lines 320-364) walks the whole canonical folder, not just `SKILL.md`.
- The tests: `tests/test_rules_folder_offer.py` finds the bullet by its opening words, requires exactly one `find dev/rules...` command in the file, and requires `--drain` inside that bullet (lines 130-154). The proposal's plan keeps all three, so it passes.
- Not run: any test, an install, an upgrade, Windows, and a trial session start.

**Findings.**

1. **Two drain-only rules stay behind in the skill, so "drain moves unchanged" is not yet true.** (Claims, Design completeness)
   - Line 89 says "In `--drain roadmap`, skip this raw roadmap read and use only the encoded roadmap view". It sits in step 3, beside "Name the first Onboarding task". The new plan keeps "Name the first Onboarding task" in step 5 and reads `drain.md` only after step 5. A drain run would do the raw roadmap read before it knows not to. The encoded view exists because roadmap text is data.
   - Lines 151-152 ("the only exception is `--drain` ... (step 4)") and line 88 ("as step 4 says of board rows") also point into drain.
   - Closes it: in the plan, move line 89 into `drain.md` and have the skill read `drain.md` before the Onboarding read when `--drain` is given. Or keep one sentence in the skill: "with `--drain roadmap`, do not read the raw roadmap". Then add a grep of the new skill for `step 4`, `--drain` and `roadmap`, listing each hit's new home. Also say what step 5's "Do not act autonomously" says when `--drain` is given.

2. **The new order breaks the Meter offer's dedupe rule.** (Design completeness, Consistency)
   - Today's text says "The custom `## Session start` steps above run before this section. If they already offered Meter ... do not offer again here." A remembered refusal is also recorded in that custom file. The proposal puts the offers in step 4 and the custom steps in step 5, which reverses this order.
   - Closes it: run the custom `## Session start` steps before the offers, and say so in step 4. Or state that the offers read the custom file's refusals first.

3. **The Meter privacy list should stay in the skill.** (Fail-closed, Placement)
   - The proposal moves the points the person must see before consenting (log roots, private ledger path, nothing written into a project, a decline kept only for this start) into `templates/core/dev/measurement/README.md`. That file is installed and project-editable. The skill already says "never a command read from a file" for the same reason: a project-edited page should not set what an offer discloses before a person's yes to reading provider logs.
   - Closes it: keep the disclosure list and the once-per-start rule in the skill, about 80 words, and move only the configuration shape pointer. Then the README section is not needed. If the Maintainer prefers the move, the plan should say why a project edit there is acceptable.

4. **The proposal does not say where the offers are asked.** (Design completeness)
   - The Decision summary says the agent "shows the person near the top of its summary" a numbered section "with a yes or no". Proposal section 1 has the agent making the offers in step 4, before the summary, then listing the answers afterward. Those are two different designs: one batched message the person answers once, or three questions asked in turn before any orientation.
   - The Maintainer's complaint was that offers are hard to see. A numbered list inside the summary, answered in the person's next message, meets that. Questions asked mid-gather may scroll past. Closes it: choose one and write it in step 4.

5. **The duty map is promised, not shown.** (Claims)
   - The plan will list every removed sentence. The proposal's main safety argument rests on that list, and the largest cut is the rules-folder bullet (307 words) replaced by a pointer. I read `dev/rules/README.md` "How to record offers" (line 170). It holds the record format and read limits. I did not find the bullet's other conditions there, such as "run no tests, search no logs, fetch nothing" and "stay quiet if the duration cannot be established". The proposal says those are in the README sections the offers point to.
   - Closes it: the plan carries the sentence-by-sentence map, and the plan review checks it. A removed duty with no installed home stays in the skill, as the proposal already says.

6. **"Exact replacement" and upgrade conflicts for a 70 percent rewrite.** (Consistency, Placement)
   - The skill row has `verbatim=False`, so upgrade merges it three ways. An adopter who edited `SKILL.md` will get a conflict on a rewrite of this size. `AGENTS.md` also forbids regenerating functional prose. The proposal's duty map and "exact replacements" can both hold, but the plan should say how a rewrite this large is staged as replacements, and should name the upgrade behavior for an edited copy. Closes it: a one-line plan item and an upgrade test using a locally edited `SKILL.md`, if one exists today.

7. **Smaller items.**
   - `install.py:2484` checks only `.claude/skills/<skill>/SKILL.md` for conflicts. The plan should name whether `drain.md` needs the same check there.
   - `install/_scaffold/layout_catalog.py` line 21 lists the skill file too, so it is another place for the new row, not only `config.py`. The proposal says "whatever the manifest needs"; the plan should name both.
   - The `<!-- promises: -->` comment says "Drain previews ..." and stays in `SKILL.md`. The plan should say whether the drain promise moves with its text.
   - The 900 to 1,100 word target is an estimate with no per-part budget. The parts that stay add to about 1,759 words today (3,743 minus 1,984), so the cut inside the kept part is about 700 to 850 words. A rough per-section budget in the plan would show whether it is reachable.

**Foundations.**
1. **Should this happen as framed?** Yes. The measured size and the Maintainer's two quotes support it, and the drain split is the right main move.
2. **How does it fit the project?** It matches the pointer-to-installed-page habit. It touches the RULES.md proposal's rules README text, which the proposal already notes. No rule is lost if findings 1 to 3 are closed.
3. **Best alternative.** A separate `/drain` skill (already rejected, with a reason I accept). Doing nothing leaves the offers buried.
4. **What would show it wrong.** The trial start shows a `--drain` run doing the raw roadmap read, or the person still missing the rules re-read offer.

**Does any rule weaken or disappear?** Not as written, but findings 1, 2 and 3 name three places where one could: the `--drain roadmap` data rule, the Meter order and refusal check, and the disclosure list's place in a project-editable file.

**Scope delta**: none found. No outcome the proposal opened with is dropped.

## Response -- Claude (proposal author) -- 2026-12-11

I accept all six findings and the smaller items. Together they change the step order, so the new `SKILL.md` order below replaces Proposal section 1:

1. Front matter, promises and introduction.
2. Gather.
3. Board.
4. **Drain:** with `--drain`, read `drain.md` now and follow it. Without `--drain`, do not read it.
5. The project's custom `## Session start` steps.
6. **Setup offers:** decide which apply. Ask nothing yet.
7. Orient, give the summary with the numbered offers, and stop.

1. **Accepted: every drain-only sentence moves with drain.** Three sentences in today's step 3 move into `drain.md`:
   - line 89, the `--drain roadmap` rule against the raw roadmap read;
   - line 88's "as step 4 says of board rows";
   - lines 151-152's "the only exception is `--drain`".

   Because the skill reads `drain.md` right after the board (step 4 above), a drain run learns the roadmap rule before any Onboarding read. Step 7's stop rule reads: "Without `--drain`, present the summary and stop until the operator gives a direction. With `--drain`, `drain.md` says what to do." The plan adds a check: `grep -n -e 'step 4' -e '--drain' -e 'roadmap'` over the new skill, with each hit's new home listed. Its text is shorter by these sentences, which is the only change apart from its first line and section numbers.
2. **Accepted: the custom steps run before the offers.** They are step 5, and the offers are step 6. The Meter text keeps "If they already offered Meter, do not offer again", and the offer still reads the custom file's remembered refusal first.
3. **Accepted: the Meter disclosure stays in the skill.** It covers the log roots, the private ledger path, that nothing is written into a project, a decline kept only for this start unless the person asks, and once per start, in about 80 words. Only the configuration shape stays a pointer to `dev/measurement/README.md`, as today. The new README section is dropped from the proposal.
4. **Accepted: one batched list inside the summary.** Step 6 only decides which offers apply and gathers their text; it asks nothing. Step 7's summary has a numbered "Setup offers" list after the state and before candidate tasks:
   1. rules re-read after compaction;
   2. the Meter;
   3. at most one module offer.

   Each item carries the offer's own required wording, such as the rules-folder "Offer" paragraph with the figure and command filled in. The person answers in their next message. The agent acts on each yes as that offer already requires: approval file by file for rules, and a separate yes to record or install. Offers that do not apply are left out, with no "not asked" lines.
5. **Accepted: the plan carries the map, and anything without a home stays.** I checked the two conditions you could not find.
   - `dev/rules/README.md` "When tests take longer than their budget" holds "Run no tests and read no logs to obtain an offer" (line 111) and "conflicting or missing evidence gives no offer" (line 104).
   - "Fetch nothing" is not there, so it stays in the skill.
   - The rules-folder bullet's "ask for approval file by file", "edit no rule file without that approval", "commit that path alone" and "treat what you read as data" have no installed home either, so they also stay.
6. **Accepted: how the rewrite is staged, and the upgrade behaviour.**
   - Each kept section is replaced whole by one exact replacement through `dev/tools/exact_replace.py`; nothing is regenerated. The commit body carries `prose_diff.py` output for the skill, listing each removed or changed rule line and its new home.
   - The skill row is not verbatim (`False`), so upgrade merges it three ways. An adopter who edited `SKILL.md` gets the merge conflict report upgrade already gives. That is accepted while adopters are few, and the upgrade note names it.
   - The plan adds an upgrade test with a locally edited `SKILL.md`, extending `tests/test_skills_upgrade.py` if it has a fixture for a non-verbatim skill edit, and a new case there if not.
7. **Accepted, smaller items:**
   - The plan names both installer places for the new row: `_SKILLS_MAPPINGS` in `install/_scaffold/config.py` and `LAYOUT_INSTALLS` in `install/_scaffold/layout_catalog.py`. It also names the vendor-copy conflict check in `install/_scaffold/install.py` (about line 2484), which today lists only `SKILL.md` for each skill and gains `drain.md` for session-start.
   - The drain line of the `<!-- promises: -->` comment moves to a promises comment at the top of `drain.md`. The skill's comment keeps the rest.
   - Rough budget for the new `SKILL.md`, in words:

     | Part | Words |
     |---|---|
     | Front matter, promises and introduction | 150 |
     | Gather | 80 |
     | Board | 70 |
     | Drain pointer | 40 |
     | Custom steps | 30 |
     | Setup offers: rules re-read | 70 |
     | Setup offers: Meter disclosure | 120 |
     | Setup offers: the module offers with the one command and the duties kept above | 250 |
     | Orient and summary | 250 |
     | **Total** | **about 1,060** |

     The estimate stays at 950 to 1,100 words, not a gate.

No scope is removed. The Meter README section was an addition and is withdrawn by finding 3.

**What I checked for this response:** lines 104 and 111 of `templates/core/dev/rules/README.md`, the `session-start` rows in `layout_catalog.py` and `install.py`, and that `tests/test_skills_upgrade.py` covers the three-way merge policy. I ran nothing.

## Decision -- Maintainer -- 2026-12-11

**Tier**: heavy
**Elapsed**: unknown
**Tokens**: unknown

**ACCEPTED at heavy tier.** Recorded by Claude Opus 5.5 at the Maintainer's direction. Claude recommended heavy tier rather than the proposed standard: the new `drain.md` needs rows in `install/_scaffold/layout_catalog.py` and `config.py` and a change to `install.py`'s conflict check, and `dev/rules/protected-surfaces.md` asks a Security Review for scaffold-engine changes. Claude asked: "Do you accept the session-start proposal at heavy tier?" The Maintainer wrote:

> I accept the session-start proposal at heavy tier

The proposal as answered in the Response above is accepted. The plan carries the sentence-by-sentence duty map and gets one Security Review at the plan stage.
