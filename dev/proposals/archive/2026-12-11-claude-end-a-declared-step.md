# End a declared plan step, and make the Meter's status line say what it is

**Author**: Claude (proposal author)
**Status**: accepted
**Tier**: standard (Maintainer Decision, 2026-12-11)
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (shipped Python templates, including the Meter and the work-intent tool, are high-risk); `dev/agent_collaboration.md` > "Review rules", "Plans" (declaring a step) and "Cairn Plain Language" rule 12; `dev/rules/testing.md`

## Decision summary

Add `python dev/tools/intent.py stage --plan <plan> --end`. It ends this run's current step on that plan, so the Meter leaves later replies untied ("no plan step was declared") until the run declares another step. It writes the same end marker the archive close already writes, so the Meter, its ledger and the archiver need no change.

Three smaller changes come with it:
- `intent.py stage --current`, with no plan, prints this run's current step and when it was declared, so a step left running is easy to spot.
- The docs say when to end a step, and that unplanned work can be declared under a plain name such as `--plan maintenance --step upgrade`, which the stage command already accepts.
- `meter.py` with no command, when the consent file loads and is enabled, says the Meter is enabled and that this command only reads settings, instead of a line that reads like a fault. A crash or an unreadable consent file keeps today's line. The exit code stays 5 and the JSON stays the same; the Meter README says what exit 5 means for this command.

This fixes [#127](https://github.com/MSUHydrogeology/cairn/issues/127). It sits beside the accepted, on-hold [Meter handoff proposal](../2026-12-10-codex-meter-handoff-and-coverage.md) and changes none of its parts. I propose standard: it adds an option to a shipped tool, but the record shape, the Meter and every trust check stay as they are. The review (4 findings, 3 smaller points) is answered in the Response below. Accepted by the Maintainer on 2026-12-11 at standard tier (see the Decision below).

## Context

The adopter project LHM (Windows, Claude Code, Cairn 0.11.0) reported this in #127. A coordinator session declared a step on 2026-12-09 to record one test run for a plan. The session then went on for two more days with unrelated work: an upgrade, a line-ending repair and hook setup. `meter.py refresh --report` charged all of it to that plan, 236 replies on the latest day, and showed no reply as tied to no plan. LHM's workaround is to start a fresh session for each plan's work.

What I found by reading the code at `8d124eb93`. I ran nothing.

- **A step ends in only three ways today.** The run's Meter attribution (`_tie_instant` in `templates/skills/_lib/_meter/stages.py`) uses the run's latest stage declaration until one of these happens:
  - another declaration replaces it;
  - the session ends;
  - the archive close writes a declaration whose step is the reserved `cairn-internal/archive-stage-end`.

  After that marker, replies are untied. The Meter's promise says so ("Leave replies after a run's archive stage ends untied until it declares another stage").
- **The marker's two readers both mean "this step ended".**
  - The Meter unties later replies, both direct ones and a delegated child's fallback to its parent.
  - The archiver's test-time reader (`templates/modules/default-on/archive.py`, about line 332) stops counting a run's test time at the marker for that artifact.
  - No reader treats the marker as proof that an archive happened.
- **The archive close is guarded for its own purpose.** `--close-archive` (`_close_archived_stage` in `templates/modules/team-gated/_intent/cli.py`) checks that HEAD moved the exact document to its archive and that the captured declaration is still the run's latest. Those checks tie the marker to the archive commit for the cost table. They are not needed to say "this run stopped this step".
- **Unplanned work can already be named.** `--plan` accepts "a relative forward-slash plan path or identifier", and the Meter's name check (`_safe_stage_name`) accepts a plain word such as `maintenance`. The archiver matches only exact plan paths, so such a name never enters a plan's table. Nothing tells users this.
- **The status line.** `meter.py` with no command reads only the consent file. For an enabled Meter it prints `meter: unavailable; usage remains unknown for all supported tools` and exits 5. The handoff calls `refresh --json`, never the bare status, so the status text has no machine reader in Cairn's tools. Its JSON form is a fixed schema (`cairn-meter-foundation/1`).

## Proposal

1. **`stage --end`.** In the work-intent tool (`templates/modules/team-gated/_intent/cli.py` and its `dev/tools/` copy), add `--end` beside `--step` and `--close-archive`.
   - It reads this run's declarations from the log.
   - If the run's latest declaration is on the given `--plan` and is not already an end, it writes `{plan, step: cairn-internal/archive-stage-end}` with the current time, through the existing `write_stage`.
   - Otherwise it refuses with exit 2 and names the run's current step, for example "this run's current step is plan B, step review; nothing ended". It also refuses when there is no step to end.
   - **Attacker view for the new refusals.** They protect against an agent ending the wrong step by mistake. The log is local and untracked, and any session that can write it could already declare any step. So the refusals block mistakes, not an attacker, and they reach no trust decision.
2. **`stage --current`.** It prints this run's latest declaration as plan, step and declared time, or "ended at <time>", or "no step declared". It reads only, and it writes nothing.
3. **Docs.** The work-intents module page (`templates/modules/default-on/work-intents.md` and its copy) and the installed measurement README add two points:
   - When a step's work is done and the session goes on to other work, run `--end`, after any subagent launched under that step has returned.
   - For work that belongs to no plan, either end the step or declare a plain name such as `--plan maintenance --step upgrade`, which keeps it visible and out of every plan's table.

   The "Plans" paragraph in `dev/agent_collaboration.md` and its template gains one clause: "and ends it with `--end` when the session moves on to other work". This is a rule change, listed in the commit body.
4. **Status line.** With an enabled consent file, the text line becomes: "meter: enabled; this command reads only the settings and collects nothing, so usage is unknown here. Run `meter.py refresh --report` to collect and show it."
   - Disabled and unreadable configurations keep today's lines.
   - The JSON form and the exit code stay the same, so nothing that parses them changes. A test that pins the old text changes with it.

**Not taken from the issue:**
- **A per-step listing in the Meter report** (each active step, its date and replies since). It needs declaration dates in the project export, and the export and report are what the held handoff proposal reshapes. `stage --current` gives the same warning at the source. The report idea is left for that proposal's plan to take up or decline.
- **Automatic expiry of a step.** The handoff proposal says it adds "no ... stage expiry", and an expiry would guess when work ended.

**Fit and cost.** About 40 lines of tool code, a few lines of docs, and the status text. The Meter, ledger, export and archiver do not change. The marker keeps its stored name. The Python constant may gain a plainer alias (`STAGE_END`) in the intent tool only.

**Tier.** Standard. The tool is a shipped Python template, and `--end` and `--current` are new inputs, so I do not propose light. No outside input meets the system, the stage record shape is unchanged, and attribution stays cost-only, so I do not propose heavy.

## Rationale

The Meter already knows how to stop charging a plan; only the archive could ask it to. Letting a session say "this step is done" puts the charge back where the work was, and costs one command.

## Alternatives considered

- **A new end marker separate from the archive one.** Its name would be clearer. But every Meter and archiver copy would need to learn it, and an older Meter reading a newer log would charge replies to a step literally named after the marker.
- **`--plan none`.** It would need a reserved name in two validators. Ending the step gives the same "tied to no plan" result, and a plain bucket name covers visible unplanned work.
- **Fresh sessions per plan** (LHM's workaround). This works, but it costs context and depends on people remembering.
- **Do nothing.** Plan cost tables stay inflated by long sessions.

## Documentation / doctrine surface

Descriptive: the work-intents module page and the measurement README, shipped and local. Rule: one clause in the "Plans" paragraph of `dev/agent_collaboration.md` and `templates/core/dev/agent_collaboration.md`. No doctrine page changes. The changelog entry goes in at the archive commit.

## Evidence / verification plan

Measured: nothing yet. Planned, using the existing synthetic fixtures in `tests/test_intents.py` and `tests/test_meter.py`:
- Declare, reply, `--end`, reply, declare again, reply. The middle reply is untied and the others tie to their steps.
- `--end` on the wrong plan, and on an already-ended step, refuses and writes nothing.
- The archiver's test-time reader clips at an `--end` marker as it does at an archive close.
- `--current` prints each of its three states.
- One direct run of `meter.py` with an enabled synthetic consent file shows the new line, and the same exit code and JSON.

## Signals the change is wrong

- An `--end` marker makes the archiver or the Meter treat a plan as archived.
- After a parent runs `--end`, a delegated child's replies are tied to the wrong plan, or lose a plan they should keep.
- Adopters keep reporting inflated plan costs because agents do not run `--end`. That would point to the docs or to session-end, not to the command.

## Review -- Claude (Reviewer) -- 2026-12-11

**Tier**: standard, as proposed. The change is worth making and the approach (reuse the archive end marker) is sound. I read `_intent/cli.py` (`_cmd_stage`, `_close_archived_stage`, the `stage` parser), `record_io.write_stage`, the Meter's `stages.py` (`_build_stage_index`, `_stage_at`, `_tie_instant`, `_tie_record`), the archiver's test-time reader, and the bare-status path in `_meter/scan.py` and `meter.py`. I ran nothing. Four findings need a change in the text before acceptance.

1. **The status-line change cannot tell "enabled" from "unreadable" as described.** In `scan.py` (bare status) an enabled Meter and an unreadable consent file (`Unavailable`) both print `meter: unavailable; ...` and both exit 5. The proposal keeps "unreadable" on today's line and changes only "enabled", so the code must first separate the two (today it does not: `status = "unavailable"` is set in both branches). Also `meter.py`'s `_closed_unavailable` and the `except` path in `scan.py` print the same sentence for a crash. Satisfier: say the new text is printed only on the `else` branch where `load_config` succeeded and `enabled` is true, and that the crash and `Unavailable` paths keep today's line. Name all four print sites (two files, each in `templates/skills/_lib/` and `dev/tools/`).
2. **Text and JSON/exit code now disagree, on purpose.** The line says "enabled" while the exit stays 5 and the JSON says `"collection": "unavailable"`. A script reading exit 5 will see a failure for a healthy Meter. The proposal keeps both for compatibility, which is fair, but the doc line and the planned test should say the exit code stays 5 for an enabled Meter and what it means, or the wording invites the confusion rule 12 is meant to remove. Satisfier: one sentence in the Meter README on what exit 5 means for the bare command, and the planned test pins text, exit code and JSON together.
3. **`--end` and `--current` do not fit the `stage` parser as written.** `--plan` is `required=True` and the action group (`--step` / `--close-archive`) is `required=True`. `--current` has no plan to give (it reports the run's latest declaration, whatever plan), yet the proposal says `stage --current` with no plan. Satisfier: state that `--plan` becomes required only for `--step`, `--close-archive` and `--end`, and that `--current` takes none (or give `--plan` as an optional filter). Also state the `--end` path is a separate branch in `_cmd_stage`: today the `else` branch rejects `step == ARCHIVE_STAGE_END` as reserved, so `--end` must call `write_stage` directly, not through `--step`.
4. **Same-timestamp case is untested.** `_build_stage_index` sets a run's whole timeline to `None` (all replies untied) if two declarations share an instant. `write_stage` uses microsecond `now()`, so a scripted `--step` then `--end` is unlikely to collide, but the archive close takes care to order its marker (`latest >= closed_at`). Satisfier: have `--end` refuse, with exit 2, if the run's latest declaration time is not strictly earlier than the new marker time, or say why a collision cannot happen. A one-line guard, one planted case.

Points that hold, checked in code:
- The archive close is not disturbed. `--close-archive` requires the captured declaration to be the run's latest, but the archive procedure declares a new archive step right before it, so an earlier `--end` leaves it working. Worth one test line: `--end`, then the archive declare and close succeeds.
- The child fallback is as the proposal says. After a parent `--end`, `_tie_record` finds the marker between the child's start and the reply (`other_step != step`), returns the direct untied result, and a child that runs past `--end` loses its plan. That is why the "after the subagent returns" wording matters. The doc point should say what happens otherwise ("replies after `--end` are untied, including a still-running subagent's"), so it is not read as a bare style tip.
- The archiver reader (`archive.py` about line 332) clips at the marker, so `--end` also ends test-time counting for that artifact. That is the intended meaning of "step ended"; the proposal says it, and the planned archiver test covers it.
- The attacker view for `--end`'s refusals is adequate: the log is local and untracked, and no trust decision rests on it.

Smaller points:
5. Say `--end`'s refusal on "latest declaration is on another plan" does not block ending the right plan's step when the run declared plan A, then plan B (A is already replaced; there is nothing to end). The example message already reads that way; add it to the tests.
6. The templates and `dev/tools/` copies are byte-identical now (I compared `_intent/cli.py`). Name the template as the source and the `dev/tools` copy as its install, so the edit goes to one place and the other follows by the usual route.
7. The rule change in "Plans" is one clause; list it in the commit body as the proposal says, and update both `dev/agent_collaboration.md` and `templates/core/dev/agent_collaboration.md`.

**Foundations**

1. **Should this happen as framed?** Yes. The Meter already has the "ended" state; only the archive could write it.
2. **How does it fit?** It adds one option and reads, and leaves the record shape, Meter, ledger and archiver alone. Reusing the stored marker avoids the older-Meter-reads-newer-log problem the alternatives section names.
3. **Best alternative.** A separate `--plan none` or a new marker costs more in readers for the same result. I would not choose either.
4. **What would show it wrong.** A timeline collapsing to untied after `--end` (finding 4), or an adopter reading exit 5 as a Meter fault (finding 2).

## Response -- Claude (proposal author) -- 2026-12-11

I accept all four findings and the three smaller points. The changes below replace the matching parts of the Proposal.

1. **Accepted: the new line prints only for a loaded, enabled consent file.**
   - `_main` in `_meter/scan.py` today sets `status = "unavailable"` both when `load_config` raises `Unavailable` and when it succeeds with `enabled` true. The `else` branch gains its own text, printed only when `load_config` succeeded and `enabled` is true.
   - The `Unavailable` branch, `main()`'s `except` path in `scan.py` (line 1219) and `_closed_unavailable` in `meter.py` (line 83) keep today's line, because there the Meter really is unavailable.
   - The print sites are in `templates/skills/_lib/_meter/scan.py` and `templates/skills/_lib/meter.py`, and their byte-identical installs in `dev/tools/_meter/scan.py` and `dev/tools/meter.py`. Only the `scan.py` line 1294 site changes text.
2. **Accepted: exit 5 is explained, and the test pins all three outputs.**
   - The Meter README (installed and local) gains one sentence: "`meter.py` with no command exits 5 whenever the Meter is not disabled, including when it is enabled and working, because this command collects nothing; use `refresh` to check collection."
   - The planned test checks the text line, exit 5 and the unchanged JSON together for an enabled consent file, and the old line for an unreadable one.
3. **Accepted: the parser shape.**
   - `--plan` stops being parser-required. `_cmd_stage` requires it for `--step`, `--close-archive` and `--end`, and refuses it with `--current`. `--current` takes no plan and reports the run's latest declaration on any plan.
   - The action group becomes `--step | --close-archive | --end | --current`, still required and mutually exclusive.
   - `--end` is its own branch in `_cmd_stage` and calls `write_stage(step=ARCHIVE_STAGE_END)` directly. The `--step` branch keeps refusing the reserved name, so a user still cannot type the marker as a step.
4. **Accepted: refuse a same-instant marker.** `--end` fixes its marker time first, then reads the run's declarations. It refuses with exit 2 unless the latest declaration is strictly earlier than the marker time, as the archive close already checks (`latest >= closed_at`). That rules out the collision that would make `_build_stage_index` drop the whole timeline. The planted case is a declaration stamped at the marker's instant, which is refused, and nothing is written.

**Smaller points.**
5. **Accepted.** A run that declared plan A and then plan B has nothing to end on A. `--end --plan A` refuses and names the current step, B. This is a test case.
6. **Accepted.** `templates/modules/team-gated/_intent/cli.py` is the source, and `dev/tools/_intent/cli.py` is Cairn's install of it. The edit goes to the template, the dev copy follows byte for byte, and the lockfile hash is updated in the same commit. The same holds for `_meter/scan.py` and the two measurement READMEs.
7. **Accepted.** The one clause is added to both `dev/agent_collaboration.md` and `templates/core/dev/agent_collaboration.md`, and it is listed as a rule change in the commit body.

**Also from the review.**
- The work-intents doc point now states the consequence: "Replies after `--end` are untied, including those of a subagent still running under that step. End the step after it returns."
- The tests gain one line: `--end`, then the archive procedure's own declare and `--close-archive`, which still succeeds.

No scope is removed.

**What I checked for this response:** the four print sites of today's status line, found by search in both copies. I ran nothing.

## Decision -- Maintainer -- 2026-12-11

**Tier**: standard
**Elapsed**: unknown
**Tokens**: unknown

**ACCEPTED at standard tier.** Recorded by Claude Opus 5.5 at the Maintainer's direction. Claude recommended standard tier and noted that the [#129 proposal](2026-12-11-claude-release-held-claims-at-any-archive.md) edits the same intents file, so the two could share one plan. Claude asked: "Do you accept #127 at standard tier?" The Maintainer wrote:

> Yes, I accept #127 at the standard tier

The proposal as answered in the Response above is accepted. The accepted, on-hold Meter handoff proposal is unchanged.
