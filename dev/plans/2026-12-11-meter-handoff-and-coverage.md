# Plan: Print the day's Meter usage at handoff and count verified subagents in any refresh order

**Source proposal**: [dev/proposals/archive/2026-12-10-codex-meter-handoff-and-coverage.md](../proposals/archive/2026-12-10-codex-meter-handoff-and-coverage.md), accepted at heavy tier (Maintainer, 2026-12-10); hold lifted (Maintainer, 2026-12-11)
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (the Meter and session code are shipped templates with byte-identical twins under `dev/tools/`); `dev/rules/custom_session_routines.md` (Goodnight usage report); `dev/rules/testing.md`

## Build summary

The full handoff prints a short, bounded summary of the latest recorded day from the saved ledger, and a verified subagent's replies count toward its parent's session and plan whatever order the Meter reads their logs in.

Three commits: the display, the session count, then links across refreshes. Wording of messages and docstrings is the implementer's, within the proposal.

Terms used below:
- A **link** is the `delegation` field on a reply: `{"parent_scope", "started_at"}`, set only when both sides agree.
- A **spawn proof** is what the parent's log says (`native_spawns`: child, parent, project, launch time). A **parent claim** is what the child's own log header says (`native_parents`: child to parent).
- A **context read** is a bounded re-read of an already-bookmarked log whose usage is never counted, as `_read_fork_parents` does today.

## What exists

Read at `2f0613046`. Meter paths are under `templates/skills/_lib/_meter/`, session paths under `templates/skills/_lib/_session/`; each has a twin under `dev/tools/`.

- **Handoff display.** `handoff.py` `meter_report_after_refresh` runs `meter.py refresh --report`, a second collection, after the locked receipt check. It drops the whole report above 16 KiB and keeps 60 lines. The proposal measured a 21,570-byte, 261-line report whose coverage line was line 260.
- **Saved-ledger reader.** `scan.py` `plan_costs(root, refresh=False)` reads the saved ledger with no collection, checks consent and the checkout, and returns the project aggregate with the note "Saved Meter ledger." It does not compare the ledger's saved remote with the consent file; `_check_project_remote` (`ledger.py` line 178) does that for refresh only. `archive.py` is its other caller.
- **Report builder.** `report.py` `build_report` already picks the latest day and builds `day_by_tool` and `day_by_plan` (untied work as "outside plans"). `render_report` adds the all-days plan table, which is what grows.
- **Session count.** `ledger.py` `_session_block` counts a reply in "this session" when `run_key == key` or `run_scope == key`. A child's `run_scope` is a scoped digest and the session `key` is a raw-run digest, so the second test never holds for real data. That explains the "Together" row of the proposal's table (session 1, expected 2).
- **Links.** `readers.py` `_attach_delegations` joins a Codex child to its parent only when the spawn proof and the parent claim are both in this refresh's batches. Retained links are reused as proof for Claude only. A Codex spawn proof and parent claim are not kept in the ledger, so a child read one refresh apart from its parent's spawn record never gets a link. Claude's proof arrives only with the launch result, after the child's replies, and its retained-row path already relinks later; Antigravity's link comes from the child alone. So the order problem is Codex's.
- **Ties.** Ties are computed at export from retained replies (`_tie_record`), so a link added to a retained reply changes its plan; folded days keep theirs.

### Planned symbols

| Symbol | Job |
|---|---|
| `report.py::render_day` | New public. Promises: print the latest recorded day's totals, coverage and incomplete reasons first, then the tool and plan tables; stay within the given encoded byte, line and line-length limits; say how many rows it left out and name the full report command; show a missing price as unknown, never zero. Reuses `build_report`, `_table` and the coverage line. |
| `report.py::_coverage_line` | New private: the coverage sentence, shared by `render_report` and `render_day`. |
| `scan.py::plan_costs` | Modify: the saved path refuses, with a fixed reason, a ledger whose saved remote for the project is missing or differs from consent. `archive.py`'s fallback gets the same refusal; showing another remote's totals is wrong there too. |
| `scan.py::_main` | Modify: new `day` command (`meter.py day`): `plan_costs(cwd, False)`, then `render_day`; prints a closed one-line answer otherwise. |
| `scan.py::main` | Modify: the catch-all answers `day` with its closed line. |
| `handoff.py::meter_report_after_refresh` | Modify: run `meter.py day`; print bounded stdout for exit 0 or 5. |
| `ledger.py::_session_block` | Modify: a reply is in the session when `run_key == key`, or its link's `parent_scope` is the `run_scope` of a reply already in the session (repeated until nothing is added, so a child's own child counts too). Drop the `run_scope == key` test. |
| `readers.py::read_records` | Modify (Codex): add `parent_owner_keys` and `child_owner_keys` to the batch, built from raw IDs in hand, so a scan can find the other side's log by its cursor `owner_key`. Not saved. |
| `readers.py::_attach_delegations` | Modify: retained links become proof for every tool; a retained unlinked Codex child gains a link from exactly one agreeing spawn proof plus its own parent claim; every join requires the reply at or after launch. |
| `scan.py::_read_context_log` | New private: one bounded context read of a prior cursor's log, extracted from `_read_fork_parents` so both share it. |
| `scan.py::_read_delegation_context` | New private: pick and make the context reads that links need (next section). |
| `scan.py::_scan_approved_sources` | Modify: call `_read_delegation_context` after the fork-parent reads, for Codex sources. |

## The work

### Commit 1: the handoff display

- **`report.py`.** `render_day(report, note, *, max_lines, max_bytes, line_chars, encode)`. Its first line names the source as the saved ledger. Then come the latest recorded UTC day, its replies, weighted tokens (`unknown`, or a trailing `+` when some replies had no price), and the coverage line. Then the tool, model and tier table, and the plan table with "outside plans". Each line is measured after `encode` (the session kernel's `encode_display`, reached through `_kernel()`). A long name is shortened so every printed row keeps its numbers. When rows do not fit, two reserved lines say "N more rows not shown" and give `python dev/tools/meter.py refresh --report`. Limits: 40 lines, 6 KiB, 160 characters, inside the handoff's 60 lines, 16 KiB and 200.
- **`scan.py`.** `day` takes no options. When `plan_costs` returns no report, it prints `meter day: <reason>` with its fixed reason and exits 5. Disabled consent exits 0. It never refreshes, never reads a project export, and prints no child diagnostics.
- **`handoff.py`.** Run `day` in place of `refresh --report`, with stderr still discarded. Exit 0 or 5 prints the bounded lines through `encode_display`; anything else keeps today's warning. The result never reaches the prune decision. Update the module promise.
- **Docs.** Both measurement READMEs: the handoff prints the day from the saved ledger. In `dev/measurement/README.md` line 129, correct "While the receipt is not `ok` or `disabled` ... skips both prunes": three named partial reasons let the prune go on. The Goodnight rule and `session-end` skill keep their fresh `refresh --report`.

### Commit 2: the session count

`_session_block` as in the symbol table. Update the sub-agent entry in `test_this_session_counts_its_subagents_and_keeps_unnamed_replies_on_the_reason_line` to the linked shape; its old shape is the bug.

### Commit 3: links across refreshes (Codex)

- **Reuse retained links.** In `_attach_delegations`, every retained linked row is proof for `(source, child scope, project)`. A new child reply with a matching parent claim reuses it, so a child's later replies need no re-read.
- **Context reads.** `_read_delegation_context` makes a context read only when new evidence arrives this refresh and its other half is missing:
  - a child read now claims a parent, with no spawn proof this run and no retained link: read the parent's whole log;
  - a spawn proof read now names a child whose retained replies have no link and whose log was not read: read the child's first line only, which carries its claim.
  Each finds the log among this source's prior cursors by `owner_key`, at most 4 logs per child, under `MAX_REREAD_BYTES` and the run's read limit. As for fork parents, a read the run cannot pay for drops the batch that asked for it, restores its cursor and adds `catching_up`, so the next refresh tries again. Context batches never enter `incoming`.
- **Joining retained children.** A retained Codex child row that is proven, a subagent, has a project and scope, has no link and no `delegation_conflict` gets a revision with the link when there is exactly one spawn proof for its source and scope, a parent claim naming the same parent, the same project, and `observed_at` at or after launch. Two proofs, or a claim and proof that disagree, add `delegation_conflict` and no link. A revision is the same retained reply (same `event_key`), so it merges and never counts twice.
- **Unchanged.** `stages.py`, the ledger schema, `READER_VERSION`, folded days, `--recover-recent`, and Claude's and Antigravity's link paths. The one change to today's Codex join is the new launch-time check.

**Each commit.** `cmp` the twins and run the scoped `install/scaffold.py upgrade --target . --finalize` on the changed installed files after checking `intent.py list` for a claim on the lockfile. Commit by path. The changelog entry and board change at archive. Doctrine surface: none.

**Order.** Implement after the Antigravity cache-read plan and the end-steps plan land: both change `scan.py` (`_scan_approved_sources`, `_refresh_ledger`, `_main`). The light messages proposal's item 4 edits other paragraphs of both measurement READMEs.

## Scope check

As the proposal accepted it, with one note: the `plan_costs` remote check also reaches `archive.py`'s saved fallback, which today could show another remote's totals.

## Shown working

Permanent tests, through public entries on a synthetic home:
- `tests/test_meter.py`, one test parameterized over the proposal's three orders (together, parent first, child first). It uses `_delegation_logs` with one parent reply added, split across refreshes, then appends a second child reply and refreshes again. Each case: day 3, session 3, plan 3 tied to C1, outside plans 0, from the `refresh --report --json` record.
- `tests/test_meter.py`, one refusal test parameterized over: the child's header names another parent, and the spawn is recorded after the child's reply. The child reply is counted once, outside plans and outside the session.
- `tests/test_meter_report.py`, one test that renders, through `build_report` and `render_day` with `encode_display`, an aggregate of 120 plans over 120 days whose latest day has 30 tool and model rows. Output stays within the limits, the day line comes first, the coverage line is present, and it says how many rows it left out.
- `tests/test_meter.py`, one refusal test through `meter.py day`, parameterized over disabled consent, an unconfigured checkout and a remote changed in the consent file after a refresh: closed line, expected exit code, no figures.
- `tests/test_session_launcher_security.py`: `_report_stub` keys on `day`. The existing tests still show the display cannot change the prune. `test_failed_meter_receipt_skips_both_pruners_and_hides_child_text` and `test_handoff_continues_the_prunes_after_a_partial_meter_refresh` rerun unchanged and show the receipt still decides.

Also: `cmp` silent for twins, `python install/verify_integrity.py --target .` passes, and `test_graph.py run -n 2 --files` on what `select HEAD` picks after each commit. No live prune and no private log.

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates (`claim_check.py`, `link_check.py`, `tests/check_cairn.py`) on the plan, docs and board, and `test_graph.py run -n 2 --files ...` on committed code and test changes.
<!-- cairn:end verification-commands -->

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
