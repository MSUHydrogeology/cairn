# Plan: End a declared step, and release held claims at any archive (#127, #129)

**Source proposal**: [dev/proposals/archive/2026-12-11-claude-end-a-declared-step.md](../proposals/archive/2026-12-11-claude-end-a-declared-step.md) (#127) and [dev/proposals/archive/2026-12-11-claude-release-held-claims-at-any-archive.md](../proposals/archive/2026-12-11-claude-release-held-claims-at-any-archive.md) (#129), accepted at standard tier and planned together (Maintainer, 2026-12-11)
**Status**: ready-to-implement
**Plan review**: required(Internal)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (shipped Python templates, including the work-intent tool and the Meter, are high-risk); `dev/rules/planning-board.md` > "Claims"; `dev/agent_collaboration.md` > "Plans", "Working tree and commits", "Verification" and "Cairn Plain Language"; `dev/rules/testing.md`

## Build summary

Add `intent.py stage --end` and `stage --current`, make the bare Meter status say "enabled", and let the post-commit hook release every claim held on a document at the commit that archives it, whichever session makes that commit.

The two proposals edit different functions of one file, `_intent/cli.py`. #127 changes `_cmd_stage` and the `stage` parser; #129 changes `_cmd_auto_release` and `_archived_holds`. They land as two commits, #127 first. Every outcome both proposals accepted is kept; nothing is cut.

Terms used below:
- A **declaration** is a `stage` line in the local log `dev/intents.jsonl`: one run, one plan, one step, one time.
- The **end marker** is a declaration whose step is the reserved name `cairn-internal/archive-stage-end` (`ARCHIVE_STAGE_END` in `_intent/record_io.py`). Today only `stage --close-archive` writes it. The Meter leaves replies after it untied, and the archiver stops counting test time at it.
- A **held claim** is a claim made with `--until-archived <document>`. Only the commit that archives that document releases it.

## What exists

I read these at `f4b607a77`. Line numbers are from the template copy.

**The work-intent tool.** `templates/modules/team-gated/_intent/cli.py` is the source; `dev/tools/_intent/cli.py` is Cairn's install of it and is byte-identical today (`cmp`, no output).
- `_cmd_stage` (line 264) declares a step through `write_stage`, or closes an archive step through `_close_archived_stage` (line 231). The `--step` branch refuses the reserved end name (line 275).
- `_close_archived_stage` fixes its marker time first, reads this run's declarations with `read_log(strict=True)`, takes the latest, and refuses unless the latest is strictly earlier than the marker (`latest >= closed_at`, line 257). The new `--end` needs the same read and the same ordering guard.
- The `stage` parser (line 776) makes `--plan` required and puts `--step` and `--close-archive` in one required, mutually exclusive group.
- `_archived_holds` (line 482) checks only claims whose `agent` equals the committer's identity, then proves each archive with `_archive_commit` (line 184). `_archive_commit` checks that HEAD deletes the exact path, adds the same name under `archive/`, keeps the title and has a valid lifecycle status.
- `_cmd_auto_release` (line 503) reads the log and the active claims, resolves identity and returns at once if none resolves (line 527), prints the `CAIRN_AGENT` shadow warning, then finds the commit's paths through `_git_toplevel`, `_head_commit_via_git` and `_committed_paths_via_git` (three warnings and an empty-paths return), then runs one release loop. The loop skips every claim whose `agent` is not the committer's (line 602), groups span-split records with `_release_group`, and releases a held claim only when `hold in archived_holds`.
- `_release_group` (`record_io.py` line 610) groups the span-split records of one agent's claim.

**The Meter.** `templates/skills/_lib/_meter/scan.py` is the source of `dev/tools/_meter/scan.py` (byte-identical). In `_main` (from line 1223), the bare command sets `status = "unavailable"` both when `load_config` raises `Unavailable` and when it succeeds with `enabled` true, and prints one f-string for both (line 1294). Three other sites print the same "unavailable" sentence for a real failure and stay as they are: the `except` path in `scan.py` `main()` (line 1219) and `_closed_unavailable` in `templates/skills/_lib/meter.py` (line 83), with their installs. Nothing in Cairn reads the bare text line: `rg "meter: (unavailable|disabled)|meter\.py --json|foundation/1"` over `templates`, `dev/tools`, `install`, `.agents` and `tests` finds only these print sites.

**Readers of the end marker; none changes.** The Meter's `_tie_instant` and `_tie_record` (`_meter/stages.py` lines 233 and 250) untie a run's replies after its end marker. The archiver's test-time reader (`templates/modules/default-on/archive.py` line 332) stops counting at it. Existing tests already cover both readers on the marker: `tests/test_meter.py::test_ended_child_stage_never_falls_back_to_the_active_parent` (ended, then declared again) and `tests/test_archive.py::test_a_graph_run_inside_a_declared_step_lands_in_that_steps_test_time`.

**Docs.**
- `templates/modules/default-on/work-intents.md` and `dev/modules/work-intents.md` are byte-identical (`cmp`, no output). The stage bullet is at line 34 and the post-commit hook bullet at line 51.
- `templates/core/dev/measurement/README.md` and `dev/measurement/README.md` are not byte-identical: Cairn's own copy is a self-hosted variant (`diff` shows the Meter section differs). Each gets the same sentences by its own exact replacement. The shared stage paragraph is template line 77 and local line 153.
- The "Plans" paragraph is `dev/agent_collaboration.md` line 298 and `templates/core/dev/agent_collaboration.md` line 385. These two also differ by design.
- Each installed file above has a row in `dev/.cairn/cairn-lock.yml`.

### Planned symbols

No new public function or class. All new helpers are private to `_intent/cli.py`; they reuse the existing record writer and archive check.

| Symbol | Job |
|---|---|
| `templates/modules/team-gated/_intent/cli.py::_run_declarations` | New private helper: return this run's declarations as (time, record) pairs from `read_log(strict=True)`, refusing a declaration without a timezone. Taken out of `_close_archived_stage` so `--close-archive`, `--end` and `--current` share one reader. |
| `templates/modules/team-gated/_intent/cli.py::_end_stage` | New private helper: fix the marker time, read this run's latest declaration, and write the end marker on the given plan through the existing `write_stage`, or refuse with a message naming the run's current step. |
| `templates/modules/team-gated/_intent/cli.py::_current_stage` | New private helper: return this run's latest declaration (or none) and one plain line saying the step and when it was declared, when it ended, or that no step was declared. Reads only. |
| `templates/modules/team-gated/_intent/cli.py::_held_release_notes` | New private helper: from the held claims this commit released, build one line per archived document naming the other sessions whose claims it released, sorted, at most three names and then "and N more". |
| `templates/modules/team-gated/_intent/cli.py::_close_archived_stage` | Modify existing helper: read declarations through `_run_declarations`; checks and behaviour unchanged. |
| `templates/modules/team-gated/_intent/cli.py::_cmd_stage` | Modify existing handler: add the `--end` and `--current` branches and check `--plan` per action. |
| `templates/modules/team-gated/_intent/cli.py::_build_parser` | Modify existing parser: `--plan` is no longer parser-required; the action group becomes `--step`, `--close-archive`, `--end`, `--current`; `--until-archived` help gains "whichever session makes that commit". |
| `templates/modules/team-gated/_intent/cli.py::_archived_holds` | Modify existing helper: drop the `agent` parameter and check every active held claim the commit touched. |
| `templates/modules/team-gated/_intent/cli.py::_cmd_auto_release` | Modify existing handler: return quietly with no active claim; find the commit's paths before printing identity warnings; release held claims whatever their agent; print the per-document note. |
| `templates/skills/_lib/_meter/scan.py::_main` | Modify existing entry: the bare status prints the new "enabled" line only when `load_config` succeeded and `enabled` is true; JSON and exit code unchanged. |

Reuse weighed: `_end_stage` reuses `write_stage` and the ordering guard of `_close_archived_stage` rather than a second marker writer. The release keeps one loop and relaxes one filter, as the #129 Response chose over a second pass. I add no `STAGE_END` alias: the #127 proposal allowed one ("may gain"), and the existing name serves.

**`code_map.py --planned` leads.** `python3 -I dev/tools/code_map.py --planned` on this plan exited 0 (19,225 symbols scanned, no diagnostics). The only lead inside the work-intent tool is `record_io.active_intents`, for `_cmd_auto_release`. It returns active claims but not the `claims` map that `_release_group` needs, so the handler keeps its own `_claim_state` read. The other leads are test-graph and session helpers with no shared job.

## The work

Edit the template copy of each file; then copy it byte for byte to the `dev/tools/` or `dev/modules/` install. The two measurement READMEs and the two collaboration guides are edited separately with the same sentences. Every prose edit is an exact replacement; nothing is rewrapped.

### Commit 1: end a declared step (#127)

1. **`stage` parser** (`_build_parser`).
   - `--plan` loses `required=True`. Its help becomes "Relative forward-slash plan path or identifier. Required with --step, --close-archive and --end; not used with --current."
   - Add `--end` ("End this run's current step on --plan, so later replies are tied to no plan.") and `--current` ("Print this run's current step and when it was declared or ended; writes nothing.") to the existing mutually exclusive group, which stays required.
   - The subcommand help becomes "Declare, end or show this run's plan step."
2. **`_cmd_stage`.**
   - Before any read: with `--current`, a given `--plan` is refused ("intent: --current shows this run's step on any plan; leave out --plan."). With any other action, a missing `--plan` is refused ("intent: --plan is required with --step, --close-archive and --end."). Both exit 2 and write nothing.
   - `--end` calls `_end_stage`. Its text output is `intent: stage ended (plan=..., step was ..., run=<12 hex>...).`; with `--json` it prints the marker record, as `--close-archive` does.
   - `--current` calls `_current_stage`, prints its line to stdout, and exits 0. With `--json` it prints the latest declaration record, or `null`.
   - The `--step` branch keeps refusing the reserved end name, so no one can type the marker as a step.
   - The existing "a delegated agent cannot supply its own ID" warning stays on `--step`, `--close-archive` and `--end`; `--current` does not print it. In that case `stage_identity` falls back to the parent's session, so `--end` would end the parent's step, and the warning is the only sign of it at run time.
3. **`_end_stage(run, plan, log_path)`.** In this order:
   1. Fix `ended_at = datetime.now(timezone.utc)`.
   2. Read this run's declarations with `_run_declarations`.
   3. Refuse, exit 2, write nothing, in each of these cases. Each message says what happened, why, and what to do (Plain Language rule 12):
      - no declaration: "intent: this run has declared no step, so there is nothing to end.";
      - two declarations share the latest instant: "intent: this run has two declarations at the same instant, so its current step is unknown; nothing ended. Declare the step again, then end it.";
      - the latest is already an end marker: "intent: this run's step on plan '<plan>' already ended at <time>; nothing ended.";
      - the latest is on another plan: "intent: this run's current step is plan '<B>', step '<review>'; nothing ended. To end it, run stage --plan <B> --end.";
      - the latest is not strictly earlier than `ended_at`: "intent: this run's latest declaration is not earlier than now, so an end could not be ordered after it; nothing ended. Check the system clock and try again." This is the same-instant guard from review finding 4: two declarations at one instant would make the Meter drop the run's whole timeline.
   4. Otherwise write `write_stage(run=run, plan=<the latest declaration's plan>, step=ARCHIVE_STAGE_END, ts=ended_at)`.

   The given `--plan` is compared after `validate_stage_name`, the same check `write_stage` applies, so a given plan path matches its stored form.
4. **`_current_stage(run, log_path)`.** It reads with `_run_declarations` and returns one of four lines: `plan '<p>', step '<s>', declared at <time>`; `plan '<p>': step ended at <time>`; `no step declared`; or, for two declarations at the latest instant, `two declarations at <time>; current step unknown`. A malformed log line makes it refuse with exit 2, as `--close-archive` does today, because the reader is shared and strict.
5. **Promises.** The `cli.py` module docstring gains "End this run's current step on the named plan, and refuse, writing nothing, when that is not the run's current step." and "Show this run's current step without writing."
6. **Bare Meter status** (`scan.py` `_main`). Split the `else` branch:
   - `config is None or not config["enabled"]`: `disabled`, exit 0, today's line.
   - `enabled` true: JSON unchanged (`"collection": "unavailable"`), exit 5, and the text line "meter: enabled; this command reads only the settings and collects nothing, so usage is unknown here. Run `meter.py refresh --report` to collect and show it."
   - `Unavailable`: today's line, exit 5.

   The `_main` Promises gain: "An enabled Meter's bare status says it is enabled, keeps exit 5 and the unchanged JSON, and points to `refresh --report`." `meter.py` does not change.
7. **Docs.**
   - **Module page** (`templates/modules/default-on/work-intents.md`, then `dev/modules/work-intents.md` byte for byte). After the stage bullet that ends "recorded for the parent session, and the tool says so.", add two bullets:
     > - `python dev/tools/intent.py stage --plan <plan> --end` ends this run's current step on that plan. Run it when the step's work is done and the session goes on to other work. The archive closeout's `stage --close-archive` already ends the archive step, so run `--end` only for a step that close did not end. Replies after `--end` are untied, including those of a subagent still running under that step. End the step after it returns. A delegated agent that cannot supply its own ID does not run it, because it would end its parent's step. It refuses, and writes nothing, when the run's current step is on another plan, has already ended or was never declared. For work that belongs to no plan, end the step or declare a plain name such as `--plan maintenance --step upgrade`; no plan's cost table counts that name.
     > - `python dev/tools/intent.py stage --current` prints this run's current step and when it was declared, or when it ended. It writes nothing.
   - **Measurement READMEs** (template line 77, local line 153). After "so start such a sub-agent in the background and stage it at once.", insert:
     > When a step's work is done and the session goes on to other work, end it with `python dev/tools/intent.py stage --plan <plan> --end`, after any sub-agent launched under that step has returned: replies after `--end` are untied, including a still-running sub-agent's. Work that belongs to no plan can instead be declared under a plain name such as `--plan maintenance --step upgrade`, which no plan's cost table counts. `python dev/tools/intent.py stage --current` shows the run's current step.
   - **Exit 5.** The accepted sentence is "`meter.py` with no command exits 5 whenever the Meter is not disabled, including when it is enabled and working, because this command collects nothing; use `refresh` to check collection."
     - In the template README it goes on its own line after "That report can include verified totals alongside a partial-recovery label." (line 69).
     - In the local README, line 95 changes from "configuration is disabled or unavailable; it does not collect." to "configuration is disabled, enabled or unavailable; it does not collect." The accepted sentence follows on its own line.
   - **Rule clause (a rule change, listed in the commit body).**
     - `dev/agent_collaboration.md`: "Each agent working on a plan step declares it first, so its cost lands" becomes "Each agent working on a plan step declares it first, and ends it with `--end` when the session moves on to other work, so its cost lands".
     - `templates/core/dev/agent_collaboration.md`: "each agent working on a plan step declares it first so its cost lands on the plan." becomes "each agent working on a plan step declares it first, and ends it with `--end` when the session moves on to other work, so its cost lands on the plan."
8. **Lockfile.** Run `python install/scaffold.py upgrade --target . --finalize` scoped to the five installed files this commit changes: `dev/tools/_intent/cli.py`, `dev/tools/_meter/scan.py`, `dev/modules/work-intents.md`, `dev/measurement/README.md` and `dev/agent_collaboration.md`. Commit the lock rows in the same commit. Another session (Antigravity, #130 Plan 1) held a claim on `dev/.cairn/cairn-lock.yml` when this plan was written. Run `intent.py list` as its own command right before this step, and serialize with that session if its claim is still open.

### Commit 2: release held claims at any archive (#129)

1. **`_archived_holds(root, actives, committed_list)`** drops `agent`. Every active claim with a string `hold` that the commit touched is checked once with the unchanged `_archive_commit`. Any failure keeps the claim and prints nothing, as today.
2. **`_cmd_auto_release`, new order.** Today's warnings keep their wording.
   1. Read the log and the active, unexpired claims. With no active claim, return 0 and print nothing. This is one small behaviour change: a resolved committer with no active claims no longer reaches the discovery warnings. The `CAIRN_AGENT` shadow warning likewise prints only when an active claim exists and the commit has paths.
   2. Resolve identity without printing.
   3. Find the commit's paths: the verified Git route, or `--paths-from-file`. Keep the route's three warnings and the empty-paths return.
   4. Print the `CAIRN_AGENT` shadow warning, under today's condition.
   5. Find `archived_holds`, only on the verified Git route. A hand-given path list is not checked against HEAD, so it never releases a held claim.
   6. Run the one release loop. A claim without a `hold` is skipped unless its `agent` equals the resolved identity; with no identity, every such claim is skipped. A held claim is released when `hold in archived_holds`, whatever its agent, through the same `_release_group` and the same skip of already-released records.
   7. Print today's count line, `intent: auto-released N claims on commit ...`. It counts every release, other sessions' included.
   8. Print the `_held_release_notes` lines. For each archived document whose released held claims include an agent other than the committer, print `intent: released held claims of <agents> at the commit that archives <document>.` With no identity, every agent counts as other.
   9. With no resolved identity, print today's unresolved-identity warning only if an active claim the hook did not release remains. Such a claim is an ordinary claim, or a held claim whose document this commit did not archive.
3. **Words.**
   - The `cli.py` docstring gains "Release every claim held on a document at the commit that archives it, whichever session holds it."
   - The `--until-archived` help changes "Released at that archive commit, or after" to "Released at that archive commit, whichever session makes that commit, or after".
   - The `_cmd_auto_release` docstring is updated to the new order.
4. **Module page** (both copies). The hook bullet, lines 51 to 54, becomes the text accepted in the #129 Response:
   > - `python dev/tools/intent.py install-hook` adds a post-commit hook that releases the committing session's claims on the paths the commit touched. A held claim (`--until-archived`) is released instead by the commit that archives its document, whichever session makes that commit, even one with no resolved identity. A claim already expired at 7 days is not active and is left as it is. In `block` mode the pre-commit check can refuse the archive commit first, when another live session holds a fresh claim on a staged file.
5. **Lockfile.** Scoped `--finalize` on `dev/tools/_intent/cli.py` and `dev/modules/work-intents.md`, in the same commit, with the same `intent.py list` check first.

### Not changed

- The Meter's stage reading, ledger and export, `archive.py`, `--close-archive`'s checks, the record shape, `_archive_commit`, the pre-commit check, `meter.py`, and `dev/rules/planning-board.md` > "Claims" (it already says a held claim "stays open until the commit that archives the document").
- `docs/measuring-costs.md` and `docs/tool-usage.md` describe `stage --step` and the hook in general terms that stay true, so they are left as they are.

**Doctrine surface:** none. Descriptive: the module page and the measurement README. Governing: one clause in the "Plans" paragraph of both collaboration guides. `CHANGELOG.md` and `dev/PLANNING.md` change at archive.

## Scope check

The same as both accepted proposals as answered in their Responses. One factual correction, not a scope change: the #127 Response (smaller point 6) says the two measurement READMEs follow byte for byte. They are not byte-identical today, because Cairn's copy is a self-hosted variant. Each gets the same sentences by its own exact replacement, and its lock row is finalized.

## Shown working

**Permanent tests**, added to `tests/test_intents.py`. Its `Guards:` already lists `dev/tools/_intent/cli.py`. Each test runs through the public `intent.py` command in the existing throwaway repository.
- `test_end_closes_the_current_step_and_current_reports_each_state`:
  1. `--current` prints "no step declared".
  2. Declare plan A, step `implement`; `--current` names it.
  3. `--end --plan A` exits 0. The new last record is `{event: stage, run: <same run>, plan: A, step: cairn-internal/archive-stage-end}`, stamped strictly after the declaration. This is the same record the archive close writes, which the Meter and archiver tests already read.
  4. `--current` says the step ended.
  5. Declaring again and running `--current` names the new step.
- `test_end_refuses_and_writes_nothing_when_it_is_not_the_runs_current_step`. One parameterized test for the promised refusal class; the log bytes are unchanged after each case:
  - no declaration;
  - declared A, then B, then `--end --plan A`, where the message names B (#127 review point 5);
  - already ended;
  - a planted declaration stamped in the future (year 2999), which hits the same-instant guard;
  - `--end` without `--plan`;
  - `--current` with `--plan`.
- `test_archive_close_ends_only_the_captured_run_after_the_exact_commit` (existing) gains one step: the archiving run runs `--end` before its final archive declaration. The later `--close-archive` must still succeed.
- `test_a_held_claim_is_released_at_its_archive_whoever_commits_it`, parameterized over the committer: `alice`, or no identity (`CAIRN_AGENT` and every harness variable in `INTENT_ENV_VARS` unset, with the fixture's empty `HOME`, so no `~/.cairn/agent.json` exists).
  1. `bob` and `carol` each hold a claim on `HELD`; the archive move is committed.
  2. Both claims are released.
  3. The hook names `bob, carol` and the document.
  4. In the no-identity case, no identity warning prints.
- `test_another_sessions_held_claim_survives_a_commit_that_does_not_archive_it`. One parameterized test for the refusal class "only a verified archive commit releases another session's held claim". In each case `bob`'s claim stays held and the hook prints no `intent:` line:
  - `alice` deletes `HELD` without archiving it;
  - `alice` archives it with a changed title;
  - `alice` runs `_auto_release --paths-from-file` naming both paths, with the hook not installed.
- `test_another_sessions_ordinary_claim_stays_open_and_the_identity_warning_stays`, parameterized:
  - `alice` commits `bob`'s claimed file: the claim stays and no identity warning prints;
  - the same commit with no identity: the claim stays and the identity warning prints;
  - an empty commit (`--allow-empty`) with no identity: no warning. This pins the move of the warning below path discovery (#129 Response 1).
- The existing same-session held-claim tests (`test_a_held_claim_survives_an_ordinary_commit_on_its_files`, `test_the_archive_move_releases_a_held_claim`, `test_deleting_a_held_document_without_archiving_it_keeps_the_claim_silently`) pass unchanged.

**Permanent test**, added to `tests/test_meter.py`. Its `Guards:` already lists `dev/tools/_meter/scan.py`.
- `test_the_bare_status_names_an_enabled_meter_and_keeps_its_exit_code_and_json`. With the default enabled consent file:
  - bare `meter.py` exits 5, and its line says "enabled" (not "unavailable") and names `refresh --report`;
  - `meter.py --json` exits 5 with the unchanged JSON (`"collection": "unavailable"`);
  - with an unreadable consent file, the line still says "unavailable".

  It checks the meaning (enabled against unavailable), not the full sentence.

**One direct check, recorded in the closeout and then discarded.** This is the #127 evidence plan's "declare, reply, `--end`, reply, declare again, reply" sequence. The Meter cannot be fed reply times between real-clock declarations through the synthetic logs, so the check works on the Meter's stage reader directly:
1. Run `intent.py stage` (declare `C1`, `--end`, declare `C2`) into a temporary project log.
2. Read that log with the Meter's `capture_project_stages` and `_build_stage_index` (`dev/tools/_meter/stages.py`).
3. Call `_tie_instant` at one instant inside each interval.
4. The expected answer is tied `C1`, untied, tied `C2`.

It would fail if `--end` wrote a record the Meter does not read as an end. It is not kept, because a permanent test of private Meter helpers is not allowed (`dev/agent_collaboration.md` > "Verification"). The archiver side needs no new check: `--end` writes the same record as the archive close, and `tests/test_archive.py` already clips test time at it.

**Twin parity and lock.**
- `cmp` is silent for `_intent/cli.py`, `_meter/scan.py` and `work-intents.md` against their installs.
- `python install/verify_integrity.py --target .` exits 0 after each commit.

**Runs.**
- While editing: the targeted tests above with `python -m pytest`.
- After each commit: `python dev/tools/test_graph.py run -n 2 --files` with the files `test_graph.py select HEAD` picks. I expect `tests/test_intents.py` and `tests/test_meter.py`. The closeout reports the interpreter and counts.
- The independent security checks run at their existing triggers; this plan adds none.
- The #129 Response marked the 311 early hand releases as not established. This plan does not measure them.

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates (`claim_check.py`, `link_check.py`, `tests/check_cairn.py`) on the plan, docs and board, and `test_graph.py run -n 2 --files ...` on committed code and test changes.
<!-- cairn:end verification-commands -->

## Plan review -- Claude (Reviewer, subagent) -- 2026-12-11

Role: Reviewer. Verdict: REVISE, one small blocking fix. The plan is sound and I would accept it once item 1 below is changed. I read the plan and the live files at `4060a7f4e`; I ran no tests, installs or probes.

**What I measured.**
- `cmp` is silent for `_intent/cli.py`, `_meter/scan.py` and `work-intents.md` against their installs, so the twin claim holds. `python install/verify_integrity.py --target .` exits 0 (157 rows match).
- Every quoted anchor exists: the stage bullet and hook bullet in `work-intents.md` (lines 34 and 51 to 54), "stage it at once" in both measurement READMEs (template line 77, local line 153), the local README's "disabled or unavailable; it does not collect." (line 95), and both "declares it first" phrases in the two collaboration guides.
- `_cmd_stage`, `_close_archived_stage`, `_archived_holds` and `_cmd_auto_release` read as the plan describes. `ARCHIVE_STAGE_END` is not in `STAGE_RESERVED_NAMES`, so `write_stage` accepts it for the end marker. The Meter's `_tie_instant` (`stages.py` line 245) returns untied for it, as the plan says.
- `scan.py` `_main` does collapse "enabled" into the "unavailable" line (the `else` branch before line 1294), so the Meter change fixes a real mislabel. The scoped `--finalize PATH` form exists in `scaffold.py upgrade --help`.

**Foundations**

1. **What already exists?** The reuse is right: `write_stage` for the marker, the ordering guard of `_close_archived_stage`, one release loop with one filter relaxed. I found no existing helper that already returns a run's latest declaration, so `_run_declarations` earns its place with three callers. `_held_release_notes` has one caller; folding it into the handler would save a symbol, but it is private and small, so I do not ask for it.
2. **Is the arc complete?** Almost. Twins, lockfile, both measurement READMEs, both guides, the Meter, the tests and the changelog timing are all named. The gaps are items 1 and 3 below.
3. **Is there a simpler set of changes, including fewer tests?** No. The tests are grouped by refusal class, as the rules ask. Each one would fail if its promise broke.

**Findings**

1. **Blocking (small): the plan drops the one warning that fits `--end`.** Item 2 of Commit 1 says the "a delegated agent cannot supply its own ID" warning stays on `--step` and `--close-archive` only. The module page text the plan adds says a delegated agent that cannot supply its own ID must not run `--end`, "because it would end its parent's step". The tool cannot tell, so the warning is the only runtime sign of that case. `stage_identity` falls back to the parent's session ID in exactly that case (`identity.py` line 318 to 327), and the warning's condition (`provider == "claude"`, session kind, no agent ID) is the same one. Printing it for `--end` costs one line of stderr; leaving it off makes the harm silent. Satisfier: change the sentence to "The warning stays on `--step`, `--close-archive` and `--end`; `--current` does not print it." Then the `--end` refusal test should not assert empty stderr on success.
2. **Non-blocking: say the shadow warning also narrows.** Commit 2 item 2 says today's warnings "keep their wording" and the `CAIRN_AGENT` shadow warning prints "under today's condition". Today it prints whenever identity resolves, even with no active claim or an empty commit. In the new order it comes after the no-claim return and the empty-paths return (steps 1 and 3), so it prints less often. That is reasonable, since it guards against cross-release and there is nothing to release in those cases, but the plan names only the discovery warnings as changed. No test pins the shadow warning (I searched `tests/test_intents.py` and `tests/conftest.py` for it and found none). Satisfier: one clause in item 2.1, "the shadow warning likewise prints only when an active claim exists and the commit has paths". A direct read settles it; no test is owed.
3. **Non-blocking: say what `--end` does after an archive.** `--close-archive` already writes the end marker, so an agent that archives a plan and then runs `--end` gets the "already ended" refusal (exit 2). The refusal is correct and its text is clear. The module page and README sentences do not mention it, and the advice to "end the step when the work is done" invites that call. Satisfier: add to the module-page bullet "The archive tool ends the plan's step itself, so run `--end` only for a step the archive did not end."
4. **Non-blocking: the `--current` and `--end` calls inherit `stage_identity`'s transcript wait.** For a child session with the Meter enabled it can retry up to ten times at half a second (`identity.py` lines 309 to 316) before it falls back to the session. This is today's behaviour for `--step` and not a defect of the plan. It is only worth knowing that a read-only `--current` can take about five seconds in that case. No change asked.

**Scope-reduction check.** Every outcome the two proposals' Responses accepted has a plan item: `--end`, `--current`, the bare Meter line, the exit-5 sentence, the rule clause, the any-session held release, the per-document note and the identity-less release. The plan's one correction (the two READMEs are not byte-identical) is true: the local README differs. No Scope delta is needed.

**Security read for #129.** The new refusal-relaxation is that a commit by any session releases another session's held claim. The attacker would be a session that wants to drop someone else's hold. The input they control is a commit; the harmful action is an early release. The release still requires `_archive_commit` to prove HEAD deletes the exact held path, adds the same name under `archive/`, keeps the title and has a valid lifecycle status, and a hand-given path list never releases a held claim. So the only way to release another session's hold is to really archive its document, which is the event the hold waits for. Claims are advisory and the pre-commit check still guards fresh claims. I find no new path. The planted cases in the plan (delete without archive, changed title, `--paths-from-file`) are the right three; they name the right refused inputs.

**Checks not run.** No test, probe, install or prose gate was run; the code does not exist yet. I did not run the "direct check" the plan describes for the Meter's stage reader; I read `_tie_instant` and `_tie_record` and found them consistent with it. I did not trace the Meter's `_build_stage_index` for a marker followed by a later declaration beyond what the existing test `test_ended_child_stage_never_falls_back_to_the_active_parent` covers.

**Questions for the Maintainer.** None.

### Plan review disposition -- Claude (Implementation author) -- 2026-12-11

All four findings answered; the plan is revised in place and marked `ready-to-implement`.

1. **Accepted (blocking).** Commit 1 item 2 now keeps the "a delegated agent cannot supply its own ID" warning on `--step`, `--close-archive` and `--end`; only `--current` leaves it out. The success test `test_end_closes_the_current_step_and_current_reports_each_state` does not assert empty stderr, so the warning cannot break it. While answering this review I saw the case myself: my `stage --step "plan revision"` from a subagent was recorded as the parent session (`kind=session`) and printed this warning.
2. **Accepted.** Commit 2 item 2.1 now says the `CAIRN_AGENT` shadow warning, like the discovery warnings, prints only when an active claim exists and the commit has paths. No test is added, as the review says.
3. **Accepted, with one wording correction.** The module-page bullet now says: "The archive closeout's `stage --close-archive` already ends the archive step, so run `--end` only for a step that close did not end." The review's text named "the archive tool", but `archive.py` does not write the marker; the closeout step `stage --close-archive` does (`dev/measurement/README.md`, "Plan costs at archive").
4. **Noted, no change.** `--end` and `--current` inherit `stage_identity`'s transcript wait (up to about 5 s for a child session with the Meter enabled), as `--step` does today.

What I checked for this answer: the review text at `55e6ccf52`, the warning output of my own `stage` call above, and the closeout steps in `dev/measurement/README.md` lines 10 to 16. I ran no tests.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
