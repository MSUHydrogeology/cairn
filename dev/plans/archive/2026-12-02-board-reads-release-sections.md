# Plan: The board tool reads Next-cell links and any release section

**Source proposal**: [accepted proposal](../proposals/archive/2026-12-02-claude-board-reads-release-sections.md)
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-02
**Rules that apply**: dev/rules/planning-board.md, dev/rules/protected-surfaces.md, dev/rules/testing.md, dev/rules/conventions.md

## Build summary

`python dev/tools/board.py --roadmap` will find a row's active plan in the Next cell as well as the Record cell, and `--roadmap --release NAME` will print any other release section as a read-only list.

Terms. A *row* is one line of the roadmap table. The *Next cell* and *Record cell* are its third and fourth columns (or second and third in the three-column table). A *drain move* is the role and action the tool offers an unattended run. Accepted decisions are those in the proposal's Response and Decision; where they differ from the first text, the Response governs. Tier: standard.

## What exists

All in `templates/skills/_lib/board.py` (the source; `dev/tools/board.py` is its verbatim copy, locked by `verbatim: true` in `dev/.cairn/cairn-lock.yml`). Function names are stable; line numbers were read at `a18686cb`:

- `_roadmap_table` picks one section: the `## Current release` section if there is one, else the first section holding an accepted table, skipping the names in its skip list. It raises on a duplicate current heading or duplicate tables, and returns the section name and rows (last three cells).
- `_roadmap_refs(text, available)` turns a cell into the set of active plan or proposal paths, from full links and from bare dated names. Archived artifacts are not in `available`, so they stay invisible.
- `_roadmap_result` calls `_roadmap_refs` on the Record cell only, builds `ids`, wait matching and `artifact` from it, and fills `role`, `move`, `eligible` and runs the claims check. `_render_roadmap` prints it. The JSON schema is `cairn-board-roadmap/1`, with a `section` field already present.
- `_roadmap_waits` and the wait loop share `_roadmap_refs`, so a change in what it reads changes wait matching too.
- `tests/test_board.py` holds the board tests; new tests go there.
- `.claude/skills/session-start/SKILL.md` and `.agents/skills/session-start/SKILL.md` are identical copies of `templates/skills/session-start/SKILL.md`. Its drain `roadmap` target names `board.py --roadmap` and the stop rules.
- Reuse: no new parser. The existing link regex, `_roadmap_visible` filter, `_roadmap_cells`, header and separator test, symbolic-link refusal and display encoder are all used as they are.

## The work

Edited: `templates/skills/_lib/board.py` (the `_roadmap_result` rows and the `_render_roadmap` renderer, both) and its copy `dev/tools/board.py` (copied, not hand-edited, then the lockfile hash synced by the normal sync command), `tests/test_board.py`, the three `session-start` copies, `dev/rules/planning-board.md`. Doctrine surface: none in `AGENTS.md` or `docs/methodology/`; `dev/rules/planning-board.md` is the deliberation layer. `docs/tool-usage.md` never names `--roadmap`, so it is left alone. The tool is a shipped Python template, so it is a high-risk surface; the proposal set the tier at standard and the Maintainer accepted it. Interpreter: the `cairn` environment's Python 3.13. Model: Haiku per `dev/.cairn/model-selection-mapping.yml`, escalated only by the retry rule. One commit by explicit paths.

1. **Next-cell links (plain `--roadmap` and `--release`).** In `_roadmap_result`, for each row collect refs from the Record cell with `_roadmap_refs` as now, and from the Next cell with a full-link-only read (the link regex only; never a bare dated name, never a link label). Union the two sets. One active artifact: judged by that artifact's declared status, as today. Two or more different ones: `ambiguous`, as today. The same union feeds wait matching, so a declared wait that names a plan linked in a Next cell now matches and parks that row (a behavior change, in the safe direction). Known limit, stated in the code comment: a full link in a Next cell that names a dependency (a Next cell reading "after" followed by a link to plan A) is read as the row's artifact when it is the only one.
2. **`--release NAME`.** Only valid with `--roadmap` (argparse error otherwise); an empty or whitespace-only `NAME` is also an argument error. The section is chosen by case-insensitive match of `NAME` against the start of a `## ` heading; an explicit `--release` bypasses the current-release filter and the skip list, except that `waiting on you` stays unreachable and stops with a message saying so. No match: `ROADMAP: stop -- release section not found`. More than one: `... ambiguous`, plus the matching headings through the display encoder. Same exit status as the other stops. If the chosen section holds two accepted tables, the existing source error stays. No version name is written into the tool.
3. **Reading the section.** If the section holds an accepted table, read it as now, including the Next-cell rule. Otherwise each top-level `- ` bullet is one item (work = the bullet text, no Next cell, links read from it with the full-link rule); bold step lines such as `**Step 1. The Consumer.**` are labels, not items. Bullets are read through the same visible-line filter as tables, so quoted lines, fences and comments never become items.
4. **Read-only output.** Under `--release`, each row has `eligible: false`, `reason: "not-drain"` and `role` and `move` null, and runs no claims check and no status lookup. `artifact` is still filled from the full-link read, so a reader sees which plan a row points to. The wait pass is skipped: no wait parks a row and no unmatched-wait notice prints. `_render_roadmap` reads `row["eligible"]` directly, so it is an edited site: it prints `not-drain` for these rows. The JSON keeps `cairn-board-roadmap/1`, fills the existing `section` field and adds no key to the schema's top level (the per-row state is `reason: "not-drain"`). Plain `--roadmap`, and so the drain `roadmap` target, reads only the current release, as now.
5. **Text.** One clause in the `Promises:` block at the top of `board.py`; one sentence in each `session-start` copy saying `--release` is read-only and not a drain target (its stop rules are not edited); one line in `dev/rules/planning-board.md` naming `--roadmap --release`.

Before editing, `intent.py stage --plan dev/plans/archive/2026-12-02-board-reads-release-sections.md --step board-release` and claim the files above. After the change, run the real command once on this repository and report each row's state against each linked plan's own `Status` line. Expected change: every row whose Next cell links an active plan (rows 1, 3, 4, 5, 6; row 2 stays `parked`) stops reading `no-active-artifact` and may offer a move, so drain on this board will see up to five rows, not two. Row 3's Next text ("ready to implement after plan 2") is a live case of the dependency limit; the closeout names it, because row 3 may show a move its own prose says to hold. The Maintainer should know this before it ships.

## Scope check

Same as the proposal as amended by its Response. The Maintainer's direction ("Let's make the board.py tool read release sections") is met by `--release`; reading all releases in one plain `--roadmap` stays declined (disposition: guard), because it would put later releases' rows in front of an unattended drain. The Maintainer accepted both parts at standard tier: "Accept, standard (Recommended)".

## Shown working

All in `tests/test_board.py`, small fixtures in `tmp_path`, expected values read from the fixture's own header text, not from the tool:

1. `test_roadmap_reads_next_cell_link`: a row whose Next cell links an active plan and whose Record cell links an archived proposal reports the plan and the move from the plan's own `Status` header. Catches: reading the wrong cell, or the archived record.
2. `test_roadmap_next_and_record_two_artifacts_ambiguous`: Next links one active artifact, Record links a different one: `ambiguous`. Also a row whose two cells link the same artifact is not ambiguous.
3. `test_roadmap_next_cell_ignores_bare_names`: a bare dated name in the Next cell does not select an artifact. Catches: the full-link narrowing being lost.
4. `test_roadmap_wait_matches_next_cell_plan`: a declared wait naming a plan linked in a Next cell parks the row.
5. `test_release_selects_named_section`: two release sections; `--release` returns the named section's rows and none of the other's.
5a. `test_release_bullets`: a bullet section gives one item per top-level bullet, none for bold step lines, quoted lines, fences or comments.
5b. `test_release_later_releases_reachable` and `test_release_waiting_on_you_stops`: the skip-list name is reachable; `waiting on you` stops with its message.
6. `test_release_rows_are_read_only`: `eligible` is false, `role` and `move` are null, state is `not-drain`, `artifact` is filled, the renderer does not raise, even when it links an accepted unclaimed plan; no claims file is read.
7. `test_release_unknown_and_ambiguous_stop`: both messages and the status; an empty `NAME` is an argument error; two tables in the chosen section raise the source error.
8. `test_roadmap_plain_unchanged_without_next_links`: plain `--roadmap` on a fixture with no Next-cell links gives the same output as the pre-change tool (expected string written in the test). Catches: the default widening. It is not asserted on Cairn's own board, where rows 5 and 6 change by design.
9. `test_release_requires_roadmap`: `--release` alone is an argument error.
10. `test_roadmap_three_column_table_next_link`: the `Work | Next step | Record` shape with a Next-cell link.
11. `test_roadmap_record_bare_name_still_selects`: a Record-cell bare dated name selects an artifact when the Next cell has none.
12. `test_release_json_shape`: schema string `cairn-board-roadmap/1`, no new top-level key.
13. `test_release_skips_waits`: a declared wait neither parks a `--release` row nor prints an unmatched notice.

No `--roadmap` test exists today, so test 8's written expected string is the only baseline for current output.

Run only `tests/test_board.py` (one file). Run no graph. Prose gates for the edited Markdown: `python tests/check_cairn.py`; the lockfile sync check for the verbatim copy. Not run by this plan: the content scan, any graph, any test outside the one file.

No independent scientific check is named in the proposal; none applies.

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates for prose. Keep canonical runtimes and standing project checks in their
existing homes.
<!-- cairn:end verification-commands -->

## Plan review -- Claude (Reviewer, ordinary pass) -- 2026-12-02

**Verdict**: REVISE. The plan is sound in shape and small, but one expected result is wrong on this repository and three behaviors under `--release` are not settled. I read this plan and the accepted proposal with its Response and Decision at `663d480e`, `templates/skills/_lib/board.py` lines 767-1175 (the `dev/tools` copy and the three `session-start` copies are identical to their sources, checked with `diff`), `dev/PLANNING.md` rows 1-8, `dev/.cairn/cairn-lock.yml` and the drain text in `session-start`. I ran `python dev/tools/board.py --roadmap --json` once. I ran no test and no graph.

**Foundations**

1. **What already exists?** The plan reuses the link regex, the visible-line filter, the cell splitter and the display encoder, and adds no parser. Nothing else in the repo reads release sections. I found no existing `--roadmap` test anywhere under `tests/` (only a top-level key list in `tests/test_board.py`), so test 8's expected string is the only baseline for the current output; say so in the plan.
2. **Is the arc complete?** Mostly. Copies are covered (`templates/skills/_lib/board.py`, `dev/tools/board.py`, the three `session-start` files; the lockfile lists the `.agents` copy and the board with their own hashes). Gaps: findings 1 to 3 below.
3. **Is there a simpler set of changes?** No. Two small pieces (Next-cell links, a read-only `--release`) are already the lean form after the Response.

**Findings**

1. **The expected result on this repository is wrong.** The plan says rows 5 and 6 change from `no-active-artifact` "and no others". I ran the tool: rows 1, 3, 4, 5, 6, 7 and 8 print `no-active-artifact`. Rows 1, 3 and 4 also hold a full link to an active plan in the Next cell (`2026-12-02-v091-upgrade-path-fixes.md`, `...-v091-graph-fixes.md`, `...-v091-test-guard-audit.md`), and all three plans carry `Status: ready-to-implement`. After the change those rows will read a plan and may offer an implementer move, and so will rows 5 and 6 if their plans carry that status. The proposal's Response item 5 repeated the same mistake ("only rows 5 and 6"). A reader following the plan would call a correct result a defect, or tune the code to match. Fix: write the expected change as "every row whose Next cell links an active plan: rows 1, 3, 4, 5, 6 (row 2 stays `parked`)", and have the implementer report each row's state against each plan's own `Status` line. Row 3's Next text ("ready to implement after plan 2") is a live example of the dependency limit the plan already states; name it in the closeout, because row 3 may now show a move that its own prose says to hold. The Maintainer should know before the change ships that drain on this board will start seeing five rows, not two.
2. **What `--release` does with waits, the renderer and the notice list is not settled.** (a) `_render_roadmap` reads `row["eligible"]` directly, so "absent or null" would raise; say `eligible: false`, `reason: "not-drain"`, `role` and `move` null, and name the renderer as an edited place. (b) `_roadmap_result` ends by listing every declared wait that matched no row as an `unmatched_waits` notice. With read-only rows and no wait matching, every wait in the repo would print as an unmatched Maintainer notice under `--release`, which is false. State whether `--release` skips the wait pass (I would: no notices, no parking) and test it. (c) State whether the `artifact` field is still filled, so a reader sees which plan a later-release row points to; I would fill it from the full-link read and skip only the status lookup.
3. **Selection edge cases.** A `NAME` that is a prefix of two headings (`v0.9` matching `v0.9.1: ...` and a later `v0.9: shipped`) stops as ambiguous, which is right, but an empty or whitespace `NAME` matches every heading; say it is an argument error. Say what happens when the chosen section holds two accepted tables (the existing code raises a source error; keep that and test it, or state the choice). Say whether a bullet section under `--release` is read by the same visible-line filter, so quoted lines, fenced blocks and comments never become items.
4. **Tests.** Add: (a) the three-column table (`Work | Next step | Record`) with a Next-cell link, since the plan names both table shapes; (b) a Record-cell bare dated name still selects an artifact when the Next cell has none (guards the Record rule while the Next rule is added); (c) the `--json` shape under `--release`, with the schema string and no new top-level key; (d) the `--release` wait case from finding 2. Test 5 bundles four checks (named section, bullets, later releases, `waiting on you`); split it so a failure names its cause.
5. **Drain safety text.** The `roadmap` target in `session-start` already says "run only" the plain `--roadmap` command, so the added sentence is a pointer and cannot widen it; that is the right size, and the text does not need further edits. One wording check for the implementer: keep the sentence to the fact that `--release` is read-only and not a drain target, with no command line that could be read as another allowed form. The template source and both live copies must stay identical (the lockfile hashes the `.agents` copy; sync it by the normal command).
6. **Model line.** Haiku is the mapped low-tier family for "execution of accepted reviewed plans" and fits once findings 1 and 2 are written into the plan; without them the implementer must decide those behaviors, which is design work above that floor. Not a blocker after revision.

**What is good.** The cause and the narrowing are stated plainly; the output boundary for `--release` is structural; the Known limit sits in the plan and the code comment; tests give expected values from fixture text; the checks run are one file plus the prose gate.

**Checks I did not run:** any test or graph, `python tests/check_cairn.py` on the revised plan, the content scan, `claim_check` after commit.

## Response -- Claude (Developer) -- 2026-12-02

Responding to the review at a76593ed. Each finding is folded into the plan above.

1. **Accepted.** Expected change on this board is rows 1, 3, 4, 5, 6, reported against each plan's own Status; row 3's dependency text is named for the closeout; the Maintainer is told before ship.
2. **Accepted.** `eligible: false`, `reason: "not-drain"`, role and move null; renderer named as an edited site; `--release` skips the wait pass (no parking, no notices); `artifact` filled from the full-link read.
3. **Accepted.** Empty `NAME` is an argument error; two tables keep the source error; bullets use the visible-line filter. Tests 7 and 5a cover them.
4. **Accepted.** Tests 10 to 13 added; test 5 split into 5, 5a and 5b.
5. **Accepted.** No edit; the implementer keeps the sentence to "read-only, not a drain target", no command line, and syncs the lockfile hash for the `.agents` copy.
6. **Accepted.** No edit; findings 1 and 2 now carry the decisions, so Haiku stands.

No blocking finding is open.

## Code review -- Claude (Reviewer, ordinary pass) -- 2026-12-02

**Verdict**: ACCEPT. No blocking finding. I read `c78ec67e`, `ebaea7a0`, `8ac7f767` and `5c3736ae` in a scratch worktree at `5c3736ae`. Tier: standard, one pass.

**Measured**
- `tests/test_board.py` in that worktree, cairn environment Python 3.13: 30 passed. No other test and no graph were run.
- `python dev/tools/board.py --roadmap --release v0.10`: every row prints `not-drain`; `--json` shows `eligible` false, `role` and `move` null on every row, and the top-level keys are the same as before (`items`, `roadmap_read`, `schema`, `section`, `skipped_symlinks`, `stop`, `unmatched_waits`).
- `--release v0.9` stops as ambiguous and lists both matching headings. Plain `--roadmap` runs and reads the current section.
- sha256 agrees across `templates/skills/_lib/board.py` and `dev/tools/board.py` (`91d9b888...`), and across `templates/skills/session-start/SKILL.md`, `.agents/skills/session-start/SKILL.md` and the ignored `.claude/skills/session-start/SKILL.md` (`ae46edef...`). Both lockfile entries in `dev/.cairn/cairn-lock.yml` carry those two hashes.

**Why a `--release` row can never yield a drain move**: in `_roadmap_result`, the `release is not None` branch appends the row and `continue`s before the status lookup, the claims check and the code that sets `role` and `move`. Those two fields are the literal `None` and `eligible` the literal `False`. The wait pass is skipped (`waits` stays empty), so nothing parks and no unmatched notice prints. The renderer needed no edit because it prints `reason` for any row that is not eligible. The `session-start` drain target still says "Run only" the plain command, and the added sentence is a pointer, not another allowed form.

**Against the plan**: items 1 to 5 are all met. Next-cell links are read by full link only (`bare=False`), unioned with the Record cell, and feed wait matching. `--release` needs `--roadmap`, rejects an empty name, bypasses the skip list, stops on `waiting on you`, and keeps the two-table source error. Bullets come from the same visible-line filter as tables. Tests 1 to 13 each have a matching test.

**Non-blocking notes**
1. In `--release` mode the Record cell is still read with bare dated names (`_roadmap_refs(record, available)`), while the plan says the artifact comes from "the full-link read". The only effect is the `artifact` column of a read-only row, so it can show a plan the row names only by bare name. Harmless; I left it. If the Maintainer wants it exact, change that one call to `bare=False`.
2. The code-block comment about the known limit sits above the `release` branch, so it reads as if it covered both branches. Accurate for the plain branch; no change needed.
3. The plan asks the closeout to run the real command and report each row against its plan's `Status` line, and to name row 3's dependency text for the Maintainer. That belongs to the closeout, which is still empty. I did not tabulate row states against plan statuses.

**Not run**: the content scan, `python tests/check_cairn.py` on this review, `claim_check`, any test outside `tests/test_board.py`, any graph. A scoped finalize of the lockfile was done by the implementer; I did not re-run `verify_integrity` (the commit message reports 19 older violations, out of scope here).

## Implementation closeout -- Claude (Implementer, Haiku) -- 2026-12-02

**Commits**: c78ec67e (step 1, Next-cell links); ebaea7a0 (steps 2 to 4, `--release`); 8ac7f767 (step 5, text); 5c3736ae (lockfile hashes for the session-start copy and board, scoped finalize); 2eb52f06 (review note 1: `--release` reads Record cells with full links only, plus its test); 8fb31625 (lockfile hash for the board after that change).

**Checks run**: `tests/test_board.py` 31 passed, run by name with the cairn environment Python 3.13. `verify_integrity` before and after each finalize: 21 to 19, then 20 to 19; no new violation. `claim_check` on this plan: no flags. No graph run. The closing graph runs (plan 2 C4, the per-host refresh before archive, and the graph-fixes refresh) are waiting for ship.

**Deviations**: `_render_roadmap` was not edited, because it already prints the row reason when a row is not eligible. The `.claude/skills/session-start/SKILL.md` copy is gitignored; its text is local only.

**Real command**: `python3 dev/tools/board.py --roadmap` (read-only, current release). Each row's state, set against the linked plan's own `Status` line:

| Row | Board state | Plan Status | Next text on the board |
| --- | --- | --- | --- |
| 1 Upgrade path | artifact-gated (no move) | ready-to-implement | not quoted here |
| 2 Modflow plan 2 | artifact-gated (no move) | ready-to-implement | "code done and reviewed; C4 closing runs at ship" |
| 3 Graph fixes | artifact-gated (no move) | ready-to-implement | "code done and reviewed (fixes 399a02ed); closing runs at ship, with one per-host refresh after step 4" |
| 4 Test guard audit | artifact-gated (no move) | ready-to-implement | "batch 1 saved about 1%; batch 2 running" |
| 5 Promise comments | artifact-gated (no move) | ready-to-implement | "code done and reviewed; closing runs at ship" |
| 6 Basilisk | parked (step text names the Maintainer's key file) | ready-to-implement | "ready to implement (heavy...); C1 waits on the Maintainer's key file" |

**Row 3 dependency text**: the earlier board text said "ready to implement after plan 2". The current text no longer says that; it says code done and closing at ship. Row 3 names plan 2 nowhere in its Next cell now, so the dependency limit did not produce a move on this run. The text that did name the dependency is no longer on the board; the limit stays in the code comment.

**Stale text, not edited here**: rows 2, 3 and 5 describe their work as done or closing, but each linked plan still reads `ready-to-implement`. Row 6's Next text reads "ready to implement" while its plan reads the same status but the row is parked by its step wording. These are for the Maintainer to reconcile.

**Remaining**: the closing graph runs listed above, at ship. The `--release` read of the current section is read-only and offers no drain move.

**Closing run (2026-12-02).** Recorded on the Mac graph: 121 test files, 120 green in the approved run plus the one fixed in b0b674902, so every ordinary test file is green at b0b674902; the eight release-only files and the Linux and Windows hosts run at certify.

## Plan costs

Saved Meter report age 400 min. Overall coverage is unknown. Recent attribution recovery was partial. 7870 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| board-text | claude-haiku-5-5 | low | 10 | 105233.475 | none |
| board-release | claude-haiku-5-5 | low | 8 | 104047.475 | none |
| board-next-cell | claude-haiku-5-5 | low | 12 | 97951.39 | none |
| plan-review | claude-sonnet-5-5 | medium | 2 | 37385.1 | none |

Commits: 12 before the archive commit (changed the plan or name it).
