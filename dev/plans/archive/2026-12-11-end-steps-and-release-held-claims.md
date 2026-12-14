# Plan: End a declared step, and release held claims at any archive (#127, #129)

**Source proposal**: [dev/proposals/archive/2026-12-11-claude-end-a-declared-step.md](../../proposals/archive/2026-12-11-claude-end-a-declared-step.md) (#127) and [dev/proposals/archive/2026-12-11-claude-release-held-claims-at-any-archive.md](../../proposals/archive/2026-12-11-claude-release-held-claims-at-any-archive.md) (#129), accepted at standard tier and planned together (Maintainer, 2026-12-11)
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (shipped Python templates, including the work-intent tool and the Meter, are high-risk); `dev/rules/planning-board.md` > "Claims"; `dev/agent_collaboration.md` > "Plans", "Working tree and commits", "Verification" and "Cairn Plain Language"; `dev/rules/testing.md`

## Build summary

Add `intent.py stage --end` and `--current`, make the bare Meter status say "enabled", and let the post-commit hook release claims held on a document at the commit that archives it, whoever commits.

Two commits, #127 first. Every accepted outcome is kept. Message, help, docstring and doc wording is the implementer's, within the texts the proposals' Responses accepted.

The **end marker** is a `stage` line with step `cairn-internal/archive-stage-end`; the Meter unties later replies.

## What exists

Read at `f4b607a77`.
- `templates/modules/team-gated/_intent/cli.py` (twin `dev/tools/_intent/cli.py`): `_close_archived_stage` already orders its marker after the run's latest declaration. `_cmd_auto_release` returns when no identity resolves, and its release filters on the committer's `agent`.
- `templates/skills/_lib/_meter/scan.py` `_main` (twin in `dev/tools/_meter/`) prints "unavailable" for an enabled Meter. No tool reads that line.
- The Meter and `archive.py` already handle the end marker and its tests exist.
- `work-intents.md` twins are byte-identical; the measurement READMEs and collaboration guides differ by design.

### Planned symbols

All in `templates/modules/team-gated/_intent/cli.py` unless named. No new public symbol; `code_map.py --planned` (rc 0) found no existing helper for these jobs.

| Symbol | Job |
|---|---|
| `_run_declarations` | New: this run's declarations, strict read; used by `--close-archive`, `--end`, `--current`. |
| `_end_stage` | New: write the marker via `write_stage`, or refuse. |
| `_current_stage` | New: the latest declaration and a line describing it. |
| `_held_release_notes` | New: one line per archived document naming other sessions released. |
| `_close_archived_stage` | Modify: read via `_run_declarations`. |
| `_cmd_stage` | Modify: `--end` and `--current` branches; check `--plan` per action. |
| `_build_parser` | Modify: the `stage` options and the `--until-archived` help. |
| `_archived_holds` | Modify: drop the `agent` parameter. |
| `_cmd_auto_release` | Modify: new order; held claims released whatever their agent. |
| `_meter/scan.py::_main` | Modify: separate the enabled line from the unavailable one. |

## The work

Edit each template, then its install.

### Commit 1: end a declared step (#127)

- **`_intent/cli.py`.**
  - `--plan` is required for `--step`, `--close-archive` and `--end`, and refused with `--current`. The action group becomes `--step | --close-archive | --end | --current`.
  - `--end` fixes its marker time, then writes the marker. It refuses (exit 2, nothing written) when the run has no declaration, two at its latest instant, has already ended, is on another plan (naming the current step), or has a latest declaration not strictly earlier than the marker (#127 review finding 4).
  - `--current` prints the step and when it was declared, when it ended, or that none was declared; `--json` prints the record or `null`.
  - `--step` still refuses the reserved marker name.
  - The delegated-agent warning prints on `--step`, `--close-archive` and `--end`, not `--current` (plan review finding 1).
- **`_meter/scan.py` `_main`.** An enabled consent file prints the accepted "meter: enabled; ..." line; exit 5 and the JSON stay. Other paths keep today's lines.
- **Docs.**
  - Module page: `--end` and `--current`. Say: replies after `--end` are untied, a running subagent's included, so end after it returns; a delegated agent without its own ID does not run it; `--close-archive` already ends the archive step (plan review finding 3); unplanned work may use `--plan maintenance --step upgrade`.
  - Both measurement READMEs: the same end-a-step points, and the accepted exit-5 sentence. The local README's "disabled or unavailable" becomes "disabled, enabled or unavailable".
  - Rule clause in both collaboration guides' "Plans" paragraph: an agent "ends it with `--end` when the session moves on to other work". This is a rule change, listed in the commit body.
- **Lockfile.** Scoped `install/scaffold.py upgrade --target . --finalize` on the changed installed files, same commit, after checking `intent.py list` for a claim on the lockfile.

### Commit 2: release held claims at any archive (#129)

- **`_cmd_auto_release`, new order.**
  1. No active claim: return quietly.
  2. Resolve identity without printing.
  3. Find the commit's paths (same Git route and warnings).
  4. The `CAIRN_AGENT` shadow warning, like the discovery warnings, now prints only with an active claim and paths (plan review finding 2).
  5. Git route only: find archived holds with the unchanged `_archive_commit`.
  6. One release loop: ordinary claims still need the committer's identity; held claims are released at their archive whatever their agent, through `_release_group`.
  7. Count line, then one line per document naming the other sessions (sorted; after three, "and N more").
  8. No identity: the identity warning prints only if an unreleased active claim remains.
- **Words.** A `cli.py` promise line, "whichever session makes that commit" in the `--until-archived` help, and the module page's hook sentence as accepted in the #129 Response. That sentence covers no-identity release, the 7-day expiry and `block` mode.
- **Lockfile.** Scoped finalize on the two changed installed files.

**Unchanged:** the Meter's stage reading, `archive.py`, `_archive_commit`, the pre-commit check, `meter.py`, `dev/rules/planning-board.md`, `docs/`. Doctrine surface: none. Changelog and board change at archive.

## Scope check

As both proposals' Responses accepted. Correction: the measurement READMEs are not byte-identical, as #127 assumed, so each is edited on its own.

## Shown working

Permanent tests in `tests/test_intents.py`, through the public command:
- `--end` writes the same marker the archive close writes, strictly after the declaration. `--current` reports none, declared and ended.
- One parameterized refusal test: no step, another plan, already ended, a planted future-dated declaration, a missing `--plan`, and `--plan` given with `--current`. The log is unchanged after each case.
- The existing archive-close test runs `--end` before its final declaration, and the close still succeeds.
- `bob` and `carol` hold one document; an archive by `alice` or with no identity releases and names both, with no identity warning.
- `bob`'s held claim survives a delete without archive, a changed title and `--paths-from-file`, silently.
- `bob`'s ordinary claim stays when `alice` commits his file; with no identity the warning prints; an empty commit prints nothing.

In `tests/test_meter.py`: the bare status for an enabled Meter says "enabled", exits 5 and keeps its JSON; an unreadable consent file still says "unavailable".

One direct check, recorded at closeout: declare, `--end`, declare, then read the log with the Meter's stage reader; expect tied, untied, tied.

Also: `cmp` silent for twins, `verify_integrity.py` passes, and `test_graph.py run -n 2 --files` on what `select HEAD` picks after each commit.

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

## Implementation closeout -- Antigravity -- 2026-12-12

Commits on `0.11.1-dev`:
- `3f941d73b` (`#127`): added `_run_declarations`, `_end_stage`, `_current_stage`, `--end`, and `--current` to `_intent/cli.py`, separated loaded-enabled from unavailable in `_meter/scan.py` `_main`, updated `work-intents.md`, both measurement READMEs, both collaboration guides, `tests/test_intents.py`, and `tests/test_meter.py`.
- `613bb5994` (`#129`): removed the `agent` filter from `_archived_holds`, reordered `_cmd_auto_release`, added `_held_release_notes` and the promise line in `_intent/cli.py`, updated `work-intents.md`, and added any-session archive release and identity-warning tests in `tests/test_intents.py`.
- `8a5eb6be1` (`#127` fix): updated `_run_declarations` in `_intent/cli.py` to return an empty list when `read_log(..., strict=True)` fails only because the unlinked ledger file does not exist (`FileNotFoundError`), keeping refusal for links and unreadable ledgers.

Verification run on macOS with Python 3.13.13:
- **Twins and integrity:** `cmp` was silent across `_intent/cli.py`, `_meter/scan.py`, and `work-intents.md` vs. their `dev/` installs; `install/verify_integrity.py --target .` passed (`157` files matched).
- **Direct Meter stage check:** drove `intent.py stage` through declare `S1`, `--end`, and declare `S2`, then read the log with `dev/tools/_meter/stages.py`: `('tied', 'dev/plans/sample.md', 'S1')`, `('untied', None, None)`, and `('tied', 'dev/plans/sample.md', 'S2')`.
- **Test graph:** ran the two directly changed test files through `test_graph.py run -n 2`: `tests/test_meter.py` passed (`56` collected cases in `1m33s` paired run, green in graph) and `tests/test_intents.py` passed (`55 passed in 63.37s`, green in graph). `test_graph.py coverage 2f14b50ca 8a5eb6be1` exited `0` (no incomplete comparisons). Under `dev/agent_collaboration.md` ("no wide run because a large file was touched") and `dev/rules/testing.md`, the remaining 19 indirect files returned by `test_graph.py select 2f14b50ca 8a5eb6be1` (triggered by edits to `dev/agent_collaboration.md`, `dev/.cairn/cairn-lock.yml`, and whole-file `_intent/cli.py` guards) are deferred to the batched graph refresh rather than run per commit.
- **Prose checks:** `claim_check.py`, `link_check.py`, and `tests/check_cairn.py` exited `0` with zero issues.

## Code review -- Antigravity (Reviewer, subagent) -- 2026-12-12

Role: Reviewer. Clean pass on `3f941d73b`, `613bb5994`, and `8a5eb6be1` (`2f14b50ca..8a5eb6be1`); no blocking findings. I read the full diff, the live templates, both source proposals, and the plan on macOS with Python 3.13.13, verified the three shipped pairs byte for byte (`cmp` silent) and installer integrity (`157` files matched), ran `claim_check.py`, `link_check.py`, `tests/check_cairn.py`, `test_graph.py coverage 2f14b50ca 8a5eb6be1` (exit `0`), `test_graph.py run -n 2 --files tests/test_intents.py tests/test_meter.py` (both reused green from the graph), and ran three disposable probes covering symlinked-ledger refusal on `--current`/`--end`, `stages.py` tie transitions (`tied`, `untied`, `tied`), and 4-agent release notes.

**Foundations**

1. **Planned symbols checked:** `_run_declarations`, `_end_stage`, `_current_stage`, `_held_release_notes`, `_close_archived_stage`, `_cmd_stage`, `_build_parser`, `_archived_holds`, `_cmd_auto_release`, and `_meter/scan.py::_main`. No unplanned symbols were added; all are private and called only within their own modules (`grep` across `dev/`, `templates/`, `install/`, `tests/`), `_intent/cli.py` carries the new `Promises:` line for any-session held-claim release, and scoped `code_map.py --changed` (`dev/tools`, `templates`) completed with zero diagnostics.
2. **Is the arc complete?** Yes. Templates, `dev/` installs, `cairn-lock.yml`, `work-intents.md`, both measurement READMEs, both collaboration guides (with the rule change named in `3f941d73b`), and `tests/test_intents.py` + `tests/test_meter.py` match the accepted proposals without crossing the plan's unchanged list.
3. **Check coverage and probes:** The new tests exercise `--end`, `--current`, all six refusal classes, bare Meter `enabled` vs `unavailable` (text, exit `5`, JSON), and any-session / no-identity held release vs non-archive routes (`rm`, changed title, `--paths-from-file`, empty commit). One non-blocking observation: `_cmd_auto_release` line 685 (`"hold" in active`) treats a hand-authored JSONL line with `"hold": null` as held, matching prior behavior (`write_claim` omits `None`); no change asked.

**What remains uncertain.** The 19 indirect files returned by `test_graph.py select 2f14b50ca 8a5eb6be1` remain stale for the batched graph refresh, and I ran no Windows or Linux VM check.

### Code review disposition -- Antigravity -- 2026-12-12

Clean pass (`5cac86529`) with no blocking findings. Noted the non-blocking observation on `"hold" in active` matching `write_claim` behavior (`None` omitted). Marked `ready-to-archive`.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| code review | gemini-4-hydrogen-high | low | 39 | 1296112.5 | none | unknown | none |
| code-review | gemini-4-hydrogen-high | low | 4 | 101335.725 | none | unknown | none |
| implement | gemini-4-hydrogen-high | low | 58 | 3256149 | 178.4 s | unknown | none |
| implement | gemini-4-neon-high | medium | 22 | 1212839.85 | 178.4 s | unknown | none |
| plan authoring | claude-opus-5-5 | high | 98 | 6604311.4 | none | unknown | none |
| plan revision | claude-opus-5-5 | high | 2 | 101210.2 | none | unknown | none |
| plan-review | claude-opus-5-5 | high | 1 | 52969.6 | none | unknown | none |
| plan review | claude-opus-5-5 | high | 1 | 55883.2 | none | unknown | none |
| archive | gemini-4-hydrogen-high | low | 8 | 154561.5 | none | unknown | none |
| plan authoring | claude-sonnet-5-5 | medium | 18 | 543137 | none | unknown | none |

Commits: 10 before the archive commit (changed the plan or name it).
