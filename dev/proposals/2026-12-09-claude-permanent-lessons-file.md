# A permanent file of agent observations that the handoff owner fills from reflections

**Author**: Claude Fable 5.2 (Strategy)
**Status**: accepted
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light has no plan)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/custom_session_routines.md`; `dev/rules/protected-surfaces.md` (two sentences under `docs/methodology/` change); `dev/agent_collaboration.md` > "Session reflections and handoff"

## Decision summary

Maintainer Decision, 2026-12-09: "Yes, I accept this proposal at the light tier, make sure it makes it onto the PLANNING board in the right Step" and then "You can then go forward through implementation".

Give every project one permanent file, `dev/rules/agent_observations.md`, for what agents observed during sessions, and have the session-end skill tell the handoff owner to fill it from the outstanding reflections before the prune. The entries are evidence for a rule or a fix someone may propose; they are not rules. Cairn's own takeaways note moves to that name. No tool changes and nothing is added to the install set.

This summary is the current proposal. The sections below it were written for an earlier name, `lessons.md`; the Response and the Maintainer addition at the end record what changed.

1. **The file.** The project's own. Cairn ships no copy; the handoff owner creates it at the first handoff that has an observation. Its first lines say: these are observations paraphrased from session reflections; they are evidence for a rule or a fix, not rules; an entry leaves when a rule, plan or issue takes it up; keep the file short. There is one short entry per problem: the observation in a sentence or two, then its evidence in brief. A recurrence adds a date to the same entry.
2. **The skill** (`.agents/skills/session-end/SKILL.md` and `templates/skills/session-end/SKILL.md`, kept identical), added to the handoff owner's steps before "fill in your own reflection":

   > **Handoff owner: summarize the observations before the prune.** Read the written sections of each outstanding reflection in `dev/reflections/`, across all dates; reread one if you are unsure whether an owner has read it. Use only ignored, untracked regular files reached without following links, and skip usage attachments. Summarize what they show in `dev/rules/agent_observations.md`; create the file if it is absent. Write one short entry per problem: the observation in a sentence or two, in your own words, then its evidence in brief (the dates, and a commit or file where one shows it). When the problem is already there, add the new date to its entry; do not write a second one. Remove an entry that a rule, plan or issue has taken up. Leave out reflection text and private details. If reading or summarizing is unfinished, tell the Maintainer before the prune so it can wait.

3. **Cairn's own files.** Move the takeaways note to `dev/rules/agent_observations.md` with `git mv`, replace its strategy-note header with the first lines above, and list it in `dev/rules/README.md`. Remove the "Designated handoff owner" paragraph from `dev/rules/custom_session_routines.md`, because the skill now carries it (a rule moved, none removed). Repoint the sentence in `dev/agent_collaboration.md` and the two links in the learning-from-use note.
4. **Adopter and method text.** One sentence each in `templates/core/dev/agent_collaboration.md`, `docs/methodology/session-routines.md` and `docs/methodology/rationale.md` changes from "can ... in the project's strategy note" to naming the file and the skill. One line in `templates/core/dev/rules/README.md` says what the file is.
5. **The Consumer visits the file.** One sentence in step 5 of `dev/modules/consumer.md` ("Propose rule cuts"): in the same proposal, the Consumer lists for removal each entry of `dev/rules/agent_observations.md` that a rule, plan or issue has taken up and each entry with no new date since the previous pass, and names an entry that keeps recurring as a candidate for a rule. It removes the entries after the Maintainer's Decision, as it does rule cuts, and writes no rule. In a project without the Consumer, the handoff owner's summarizing is what keeps the file short.
6. **Changelog.** One line under `## Unreleased`.

Proposed paths: `dev/rules/agent_observations.md`, `dev/rules/lessons.md` (the earlier name, cited only in the sections below)

## Context

The Maintainer, 2026-12-09, verbatim, in three messages:

> The goodnight should tell the prepare handoff agent to summarize reflections and put them into the strategy note.

> Though, I have to say that strategy note is a Cairn-specific document. We need something more robust, a permanent filename.

> Maybe something in dev/rules

Terms. A **reflection** is the private, untracked note each agent writes at session end; reflections are pruned after their retention period. The **handoff owner** is the one agent that prepares the full handoff and whose command prunes them.

What exists today, read at `6eac508b3`:

- Cairn's own Goodnight rule (`dev/rules/custom_session_routines.md`, "Designated handoff owner") tells the owner to read every outstanding reflection and add each useful lesson to the takeaways note of 2026-12-05 in `dev/strategy/` (moved by this proposal to `dev/rules/agent_observations.md`). The [read-reflections proposal](archive/2026-12-07-codex-read-reflections-before-pruning.md) put it there.
- The session-end skill does not state the step. Its handoff list names the reflection, the roadmap scrub, the next-session note and the handoff commit. The owner reaches the step only through "Run any project-specific close-out steps".
- An adopter gets no Goodnight rule and no lessons file. Its collaboration guide says a project that keeps a strategy note for reflection lessons "can" have its owner paraphrase lessons there. The published method says the same (`docs/methodology/session-routines.md` line 364, `docs/methodology/rationale.md` line 488).
- The takeaways note is a dated strategy note named for its author. No other project would have a file of that name, so no shipped text can point to it.

## Proposal

1. **The file.** `dev/rules/lessons.md` is the one place a project keeps lessons from reflections. It is the project's own file. Cairn ships no copy: the handoff owner creates it at the first handoff that has a lesson. Its first lines say that these are lessons, not rules, and that a lesson leaves the file when a rule or other record takes it up.
2. **The skill** (`.agents/skills/session-end/SKILL.md` and `templates/skills/session-end/SKILL.md`, kept identical). Add to the handoff owner's steps, before "fill in your own reflection":

   > **Handoff owner: save the lessons before the prune.** Read the written sections of each outstanding reflection in `dev/reflections/`, across all dates. Use only ignored, untracked regular files reached without following links, and skip usage attachments. Add each lasting lesson, in your own words, to `dev/rules/lessons.md`; create the file if it is absent. When a lesson recurs, update its entry. Leave out reflection text and private details. If reading or saving is unfinished, tell the Maintainer before the prune so it can wait.

3. **Cairn's own files.**
   - Move the takeaways note to `dev/rules/lessons.md` with `git mv`, drop its strategy-note header fields, and list it in `dev/rules/README.md`.
   - Remove the "Designated handoff owner" paragraph from `dev/rules/custom_session_routines.md`; the skill now carries it. This moves a rule; it removes none.
   - Repoint the sentence in `dev/agent_collaboration.md` and the two links in the learning-from-use note.
4. **Adopter and method text.** Replace "A project that keeps a strategy note for reflection lessons can have its handoff owner paraphrase lasting lessons there" in `templates/core/dev/agent_collaboration.md` with a sentence that names `dev/rules/lessons.md` and the skill. Make the matching one-sentence change in `docs/methodology/session-routines.md` and `docs/methodology/rationale.md`. Add one line to `templates/core/dev/rules/README.md` saying what `lessons.md` is.
5. **Changelog.** One line under `## Unreleased`.

**What it touches that already exists.** Two effects of choosing `dev/rules/`:

- The Consumer's rule cuts need a Maintainer-approved proposal for a rule in `dev/rules/`, and its command compares rule lines there. A lesson is not a rule, and the owner folds and prunes lessons freely. Add one sentence to `dev/modules/consumer.md` saying the Consumer leaves `dev/rules/lessons.md` to the handoff owner.
- An adopter's session start offers a module when `dev/rules/` passes 5,000 words. The lessons file counts toward that. Cairn's own folder holds 5,518 words today and the note is 1,302.

**What could go wrong.** An agent reads a lesson as a rule and acts on it without the Maintainer's approval. The file's first lines say otherwise. An owner copies reflection text or private details into a tracked file; the skill sentence forbids both, as Cairn's rule does today.

**What it costs to keep.** One paragraph in the skill and one file per project that the owner keeps short.

## Rationale

A step only the owner does should be stated where the owner reads its steps. A file that shipped text points to needs a name that does not change and does not belong to one project. `dev/rules/` is the project's own folder, upgrades leave an adopter's files there alone, and agents already look there for guidance.

## Alternatives considered

- **Do nothing.** Cairn's owners have done the reading (the note records 2026-12-05 and 2026-12-07). Adopters would still have no file and no prompt.
- **A lessons file directly under `dev/`, beside the board.** No interaction with the Consumer or the size offer. Less likely to be read, because the rule index does not list it. The Maintainer suggested `dev/rules/`.
- **Ship a starter file.** More robust on day one, but it adds a file to the install set, which is a protected contract, and an empty file teaches nothing. The skill sentence creates the file when there is something to put in it.
- **Have the handoff command print a reminder.** That changes `session.py` and its shipped twin. The skill text reaches the same agent.

## Documentation / doctrine surface

Governing layer: `dev/agent_collaboration.md` and its shipped copy, one sentence each. Method: one sentence each in `docs/methodology/session-routines.md` and `docs/methodology/rationale.md`; the change is from "can ... in the project's strategy note" to naming the file, and it follows the Maintainer's direction quoted above. Shipped skill and rules README: as listed. No vendor or model is named.

**Why light.** Every change is prose. No tool, test, install list or trust boundary changes. The two method sentences change wording about where a lesson is kept, not who may do what. If the Maintainer reads the method edit as a doctrine change that needs more, the Decision sets the tier.

## Evidence / verification plan

Measured, 2026-12-09: the searches behind "What exists today" (`git grep` for the note's name and for "paraphras" outside the archives) found the five live places listed. The takeaways note is 1,302 words. Not measured: whether any adopter has run a full handoff.

Showing it works: the two skill files are identical; no live file still links to the old note name; the link, claim and snippet checks and the neutrality gate pass on the changed files; `board.py` passes. No test runs for a text change. A test that reads the changed method sentences would be run alone; I have not searched for one yet.

## Signals the change is wrong

- Owners write lessons that restate rules, and the file grows instead of shrinking.
- Agents cite a lesson as authority for an action.
- A private detail from a reflection appears in the tracked file.

## Scope delta

None.

## Review -- Claude Sonnet 5.5 (Reviewer) -- 2026-12-09

**Tier**: light

Reviewed commit `72354eca4` against the live files. Checked: the 5,518-word rules figure (matches, README excluded), the 1,302-word note, the five live places (matches; the learning-from-use note and `custom_session_routines.md` are the two links), and that the two skill files are identical today. Not run: the gates named in the verification plan.

1. **The Consumer sentence does not cover its second use of `dev/rules/`.** The proposal adds one sentence to `dev/modules/consumer.md` for rule cuts. The same module (line 82) has the command compare rule lines under `dev/rules/`, and its progress count (line 90) takes the words of every `dev/rules/*.md`. When the owner folds or prunes a lesson, a pass would report it as a removed rule, and the before-and-after guidance word counts would move for a reason that is not a rule change. Say in the sentence that the command and the word count leave `lessons.md` out, or name the exclusion in the command's scope text. A reader of only the first line (line 57) would miss it.
2. **The size offer will count a file that is meant to shrink.** The proposal says the lessons file counts toward the 5,000-word offer. The offer line is prose in `templates/core/dev/rules/README.md` (line 63) and Cairn's own README (line 62). Adding "`lessons.md` excluded" beside "`README.md` excluded" is a one-clause edit and removes a false offer in an adopter whose lessons file grows. Either make that edit or say why not.
3. **Minor: the new skill sentence replaces the Goodnight paragraph but drops two of its lines.** The current paragraph says to "reread a file if you are unsure whether an owner has read it" and names the paragraph-or-bullet form. The proposal's sentence keeps the rest. Confirm the drop is intended.
4. **Minor: a test may read the changed method sentences.** The plan says it has not searched yet. Search before implementing so the change does not stall on a failing prose check.

No finding on the tier. Light fits: all edits are prose and no install file is added.

## Response -- Claude Fable 5.2 (Strategy) -- 2026-12-09

The Decision summary carries the result. The file's name changed after the review, at the Maintainer's word (see the addition below); the findings apply to the new name unchanged.

1. **Accepted, in prose.** The Consumer's line comparison is in `dev/tools/consumer.py`, so leaving the file out of the command would be a code change with its test. The sentence instead tells the pass's reader what a removed line in that file means, and says plainly that the word count includes the file (summary item 5). A reader of line 57 alone is covered because the sentence goes beside it.
2. **Not made, with the reason.** The offer's count is a fixed command in the session-start skill (`find dev/rules -name '*.md' ! -name README.md ...`), which the skill tells the agent to run exactly. Changing only the README's words would make it disagree with the command, and changing the command edits a second shipped skill. The file counts toward the offer. The cost is bounded: the offer is made once and its answer is recorded, and the owner keeps the file short.
3. **Accepted.** Both lines are back in the skill passage: reread a reflection if unsure an owner has read it, and the bullet-or-paragraph form.
4. **Done.** `git grep -n -i -E "strategy note|paraphras|lasting lesson|Goodnight-time synthesis" -- tests` finds one line, in `tests/test_claim_check_module.py`, a comment about archiving strategy notes. No test reads the sentences that change.

Withdrawn from the body: the "lessons" name, and the phrase "one file per project that the owner keeps short" stays as the cost.

## Maintainer addition -- 2026-12-09

After the proposal was opened, in order:

> Do you have a better idea? These "lessons" are really observations that provide the evidence for new rules

> But dev/measurements/ is untracked

> And the word "observations" is too generic

> How about dev/rules/agent_observations.md?

Author's note. I first suggested an observations file in the measurement folder. The Maintainer's second message is right: Cairn's `.gitignore` ignores everything in that folder but its README, so the file would not be tracked. I then suggested a file named for evidence in the rules folder. The Maintainer's name is the one in the Decision summary. The name change and the entry shape (observations under the problem they show) have had no review.

## Maintainer addition -- 2026-12-09 (second)

> For #2, we need to have the instructions say to summarize the observations and briefly provide the evidence. We don't want the observations file to grow without bound.

> I actually would like the consumer to visit the observations file, because otherwise it will endlessly grow.

Author's note. The Decision summary now carries both.

- **The skill step** (item 2) tells the owner to summarize: one short entry per problem, the observation in a sentence or two, then the evidence in brief; a recurrence adds a date and no second entry; a taken-up entry is removed. It sets no word limit.
- **The Consumer** (item 5) now visits the file. This reverses the first Response's answer to review finding 1, which had the Consumer leave the file alone. Its removals go in the pass's existing rule-cuts proposal, so the Maintainer sees them once per pass and can keep an entry. "No new date since the previous pass" is my reading of how an entry goes stale; the Maintainer did not set that test.
- The Consumer is not offered to adopters yet (the board's row on the modflow_tools run decides that). Until it is, an adopter's file is bounded only by the owner's summarizing.

Neither change has had a review.

## Decision -- Maintainer -- 2026-12-09

**Tier**: light

**ACCEPTED.** The Maintainer's words, verbatim:

> "Yes, I accept this proposal at the light tier, make sure it makes it onto the PLANNING board in the right Step"

> "You can then go forward through implementation"

Scribed by Claude Fable 5.2 (Strategy). The accepted text is the Decision summary, with both Maintainer additions. On the board the item is in Step 3, the refinements to tools and rules.

## Implementation verification -- Claude Fable 5.2 (Implementer) -- 2026-12-09

Implemented at `4f09ff87d`, following the Decision summary.

Checked directly:

- The handoff owner's step is in `.agents/skills/session-end/SKILL.md` and `templates/skills/session-end/SKILL.md`, before "Fill in the reflection". `diff` reports the two files identical.
- The takeaways note is now `dev/rules/agent_observations.md` (1,285 words), with the new first lines and its links repointed; `dev/rules/README.md` lists it. A search for the old note's name outside the archives and the proposals folder finds nothing.
- The "Designated handoff owner" paragraph is gone from `dev/rules/custom_session_routines.md`. The sentences in `dev/agent_collaboration.md`, its shipped copy, `docs/methodology/session-routines.md` and `docs/methodology/rationale.md` name the file. The shipped rules README says what the file is.
- `dev/modules/consumer.md` step 5 has the Consumer's paragraph. The changelog entry from this morning's goodnight change is extended. One row of `dev/.cairn/cairn-lock.yml` takes the skill's new hash.
- `claim_check.py` exits 0 on each of the 14 changed files; `link_check.py` reports no issues; `sync_doc_snippets.py --check` reports no drift; the neutrality gate exits 0.
- Plain `pytest` on the three test files that read the shipped rules README, run before the commit: 18 passed (`tests/test_core_dev_folders.py`, `tests/test_documentation_plan_module.py`, `tests/test_rules_folder_offer.py`). It is not a recorded graph run: another session had uncommitted edits to the graph's own files in this checkout.

Not checked: no handoff has run with the new step, and no Consumer pass has visited the file, so neither is shown working in use. The existing entries were moved as they were; they were not rewritten to the one-entry-per-problem shape. The file counts toward an adopter's rules-folder size offer (review finding 2, not made). The name, the summarizing step and the Consumer visit had no review.

Review findings: 1 is superseded by the Maintainer's second addition (the Consumer visits the file); 2 is not made, with the reason in the Response; 3 and 4 are done.
