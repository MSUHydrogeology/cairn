# A permanent lessons file that the handoff owner fills from reflections

**Author**: Claude Fable 5.2 (Strategy)
**Status**: awaiting-review
**Review**: usual
**Proposed tier**: light
**Plan review**: none (light has no plan)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/custom_session_routines.md`; `dev/rules/protected-surfaces.md` (two sentences under `docs/methodology/` change); `dev/agent_collaboration.md` > "Session reflections and handoff"

## Decision summary

Give every project one permanent file for lessons, `dev/rules/lessons.md`, and have the session-end skill tell the handoff owner to read the outstanding reflections and paraphrase their lasting lessons into it before the prune. Cairn's own takeaways note moves to that name. No tool changes and nothing is added to the install set.

Proposed paths: `dev/rules/lessons.md`

## Context

The Maintainer, 2026-12-09, verbatim, in three messages:

> The goodnight should tell the prepare handoff agent to summarize reflections and put them into the strategy note.

> Though, I have to say that strategy note is a Cairn-specific document. We need something more robust, a permanent filename.

> Maybe something in dev/rules

Terms. A **reflection** is the private, untracked note each agent writes at session end; reflections are pruned after their retention period. The **handoff owner** is the one agent that prepares the full handoff and whose command prunes them.

What exists today, read at `6eac508b3`:

- Cairn's own Goodnight rule (`dev/rules/custom_session_routines.md`, "Designated handoff owner") tells the owner to read every outstanding reflection and add each useful lesson to `dev/strategy/2026-12-05-claude-reflection-takeaways.md`. The [read-reflections proposal](archive/2026-12-07-codex-read-reflections-before-pruning.md) put it there.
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
