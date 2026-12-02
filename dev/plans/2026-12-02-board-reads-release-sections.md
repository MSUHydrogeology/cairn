# Plan: The board tool reads Next-cell links and any release section

**Source proposal**: [accepted proposal](../proposals/archive/2026-12-02-claude-board-reads-release-sections.md)
**Status**: awaiting-plan-review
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

Edited: `templates/skills/_lib/board.py` and its copy `dev/tools/board.py` (copied, not hand-edited, then the lockfile hash synced by the normal sync command), `tests/test_board.py`, the three `session-start` copies, `dev/rules/planning-board.md`. Doctrine surface: none in `AGENTS.md` or `docs/methodology/`; `dev/rules/planning-board.md` is the deliberation layer. `docs/tool-usage.md` never names `--roadmap`, so it is left alone. The tool is a shipped Python template, so it is a high-risk surface; the proposal set the tier at standard and the Maintainer accepted it. Interpreter: the `cairn` environment's Python 3.13. Model: Haiku per `dev/.cairn/model-selection-mapping.yml`, escalated only by the retry rule. One commit by explicit paths.

1. **Next-cell links (plain `--roadmap` and `--release`).** In `_roadmap_result`, for each row collect refs from the Record cell with `_roadmap_refs` as now, and from the Next cell with a full-link-only read (the link regex only; never a bare dated name, never a link label). Union the two sets. One active artifact: judged by that artifact's declared status, as today. Two or more different ones: `ambiguous`, as today. The same union feeds wait matching, so a declared wait that names a plan linked in a Next cell now matches and parks that row (a behavior change, in the safe direction). Known limit, stated in the code comment: a full link in a Next cell that names a dependency (a Next cell reading "after" followed by a link to plan A) is read as the row's artifact when it is the only one.
2. **`--release NAME`.** Only valid with `--roadmap` (argparse error otherwise). The section is chosen by case-insensitive match of `NAME` against the start of a `## ` heading; an explicit `--release` bypasses the current-release filter and the skip list, except that `waiting on you` stays unreachable and stops with a message saying so. No match: `ROADMAP: stop -- release section not found`. More than one: `... ambiguous`, plus the matching headings through the display encoder. Same exit status as the other stops. No version name is written into the tool.
3. **Reading the section.** If the section holds an accepted table, read it as now, including the Next-cell rule. Otherwise each top-level `- ` bullet is one item (work = the bullet text, no Next cell, links read from it with the full-link rule); bold step lines such as `**Step 1. The Consumer.**` are labels, not items.
4. **Read-only output.** Under `--release`, each row has `role`, `move` and `eligible` absent or null, state `not-drain`, and runs no claims check. The JSON keeps `cairn-board-roadmap/1`, fills the existing `section` field and adds no key to the schema's top level (the per-row state is `reason: "not-drain"`). Plain `--roadmap`, and so the drain `roadmap` target, reads only the current release, as now.
5. **Text.** One clause in the `Promises:` block at the top of `board.py`; one sentence in each `session-start` copy saying `--release` is read-only and not a drain target (its stop rules are not edited); one line in `dev/rules/planning-board.md` naming `--roadmap --release`.

Before editing, `intent.py stage --plan dev/plans/2026-12-02-board-reads-release-sections.md --step board-release` and claim the files above. After the change, run the real command once on this repository and report each row's state; rows 5 and 6 are expected to change from `no-active-artifact` and no others.

## Scope check

Same as the proposal as amended by its Response. The Maintainer's direction ("Let's make the board.py tool read release sections") is met by `--release`; reading all releases in one plain `--roadmap` stays declined (disposition: guard), because it would put later releases' rows in front of an unattended drain. The Maintainer accepted both parts at standard tier: "Accept, standard (Recommended)".

## Shown working

All in `tests/test_board.py`, small fixtures in `tmp_path`, expected values read from the fixture's own header text, not from the tool:

1. `test_roadmap_reads_next_cell_link`: a row whose Next cell links an active plan and whose Record cell links an archived proposal reports the plan and the move from the plan's own `Status` header. Catches: reading the wrong cell, or the archived record.
2. `test_roadmap_next_and_record_two_artifacts_ambiguous`: Next links one active artifact, Record links a different one: `ambiguous`. Also a row whose two cells link the same artifact is not ambiguous.
3. `test_roadmap_next_cell_ignores_bare_names`: a bare dated name in the Next cell does not select an artifact. Catches: the full-link narrowing being lost.
4. `test_roadmap_wait_matches_next_cell_plan`: a declared wait naming a plan linked in a Next cell parks the row.
5. `test_release_selects_named_section`: two release sections, `--release` returns the named section's rows and none of the other's; a bullet section gives one item per top-level bullet and none for bold step lines; `--release "later releases"` is reachable, and `waiting on you` stops.
6. `test_release_rows_are_read_only`: no row has a `role` or `move`, state is `not-drain`, even when it links an accepted unclaimed plan; no claims file is read.
7. `test_release_unknown_and_ambiguous_stop`: both messages and the status.
8. `test_roadmap_plain_unchanged_without_next_links`: plain `--roadmap` on a fixture with no Next-cell links gives the same output as the pre-change tool (expected string written in the test). Catches: the default widening. It is not asserted on Cairn's own board, where rows 5 and 6 change by design.
9. `test_release_requires_roadmap`: `--release` alone is an argument error.

Run only `tests/test_board.py` (one file). Run no graph. Prose gates for the edited Markdown: `python tests/check_cairn.py`; the lockfile sync check for the verbatim copy. Not run by this plan: the content scan, any graph, any test outside the one file.

No independent scientific check is named in the proposal; none applies.

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates for prose. Keep canonical runtimes and standing project checks in their
existing homes.
<!-- cairn:end verification-commands -->

## Plan review -- <reviewer> -- <YYYY-MM-DD>

Awaiting review.

## Code review -- <reviewer> -- <YYYY-MM-DD>

Awaiting code.

## Implementation closeout -- <agent> -- <YYYY-MM-DD>

Awaiting implementation.
