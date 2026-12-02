# Plan: Fix the 0.7 and 0.8 upgrade path found by two adopters

**Source proposal**: [accepted proposal](../proposals/archive/2026-12-01-claude-v091-upgrade-path-fixes.md)
**Status**: awaiting-plan-review
**Plan review**: required(Security Review)
**Opened**: 2026-12-02
**Rules that apply**: dev/rules/protected-surfaces.md, dev/rules/testing.md, dev/rules/conventions.md

## Build summary

An adopter coming from 0.7 or 0.8 can upgrade to 0.9.1 without reading installer code: the 0.7 layout is accepted, stale hooks and old documentation-plan paths are named before they bite, and the module list, merge base and file lists come out right.

Terms. The *roster* is the module list a lockfile records. A *merge base* is the saved copy of the old template that a later upgrade merges against (`base_cache` in the lock). Items below are numbered as in the accepted proposal. Board step 1 of v0.9.1.

## What exists

All in `install/_scaffold/upgrade.py` (function names are stable; the proposal's line numbers were read at `2de3f3c2` and may have moved):

- `_layout_plan` reads the lock roster once and uses it three times: the row skip, the "lockfile does not match the selected installer owner" block, and the write-back. `succeed_retired_modules` (imported at the top; used for new files near `lock_modules`) already maps old module names to successors.
- `_LAYOUT_MOVES` lists each old and new tool path. `_cmd_documentation_plan_moved` and the 0.8.1 move message already exist.
- `_prepare_module_discovery` and `_record_discovery_outputs` already render and record the lock-recorded module inventory file; `install.py` `_reconcile_generated_blocks` already refuses to remove an entry the adopter edited.
- The shared printer that cuts file lists to six names (`by_kind[kind][:6]`).
- `dev/tools/_intent/hooks.py` already reads hooks safely (`core.hooksPath`, worktrees, `GIT_*` scrub, no link following, linked hooks refused). It is a dev tool, not shipped to adopters, so the installer gets its own small reader that copies the approach; reuse of the file itself is not possible.
- `tests/test_upgrade.py` holds the upgrade tests; new tests go there.

## The work

Edited: `install/_scaffold/upgrade.py`, `tests/test_upgrade.py`, `install/UPGRADE.md`. Doctrine surface: none beyond `install/UPGRADE.md` (descriptive, per `dev/DOCUMENTATION_PLAN.md`); no `docs/methodology/` change. `install/_scaffold/` is a high-risk surface, so the heavy tier's one Security Review reads this plan before C1. Interpreter: the `cairn` environment's Python 3.13. Models follow `dev/.cairn/model-selection-mapping.yml`, escalated only by the retry rule. Each chunk is one commit by explicit paths.

| # | Chunk | Gate | Ships |
|---|---|---|---|
| C1 | Item 1, 0.7 layout accepted | Security Review | one mapping, test |
| C2 | Item 8, merge base repoint | C1 | repoint, test |
| C3 | Item 2, stale hook report | C2 | reader, message, test |
| C4 | Item 3, inventory re-render | C3 | `--apply` step, test |
| C5 | Items 4 and 5, old-path list and `--full-list` | C4 | scan, option, tests |
| C6 | Items 2, 4, 6, 7 prose | C5 | `UPGRADE.md` |
| C7 | Code review, closing runs | C6 | named tests, prose gates |

**C1.** In `_layout_plan`, map the roster once with `succeed_retired_modules` where it is read, so the skip, the block and the write-back all see successor names; the lock the step writes names `work-intents` and `test-graph`. A 0.7 row that no longer skips can now block as "unlisted copy requires reconciliation"; intended. Safe because the input is the lockfile, which a cloned repo controls, and a lock naming `test-graph` is accepted today; the ancestry and receipt checks stay. Test `test_a_07_lock_with_old_module_names_upgrades`: a lock generated from the `v0.7.0` tag (both old modules), read-only plan then apply, plus a case showing the unlisted-copy block. If the tag lock cannot be built, the plan closeout says the source and hash match is unchecked.

**C2.** In `--apply`, when a record's destination moved, set its `base_cache` to the new cache path, only if that file exists inside the base folder and no link is followed (reuse the existing path-containment helpers). Test `test_the_moved_documentation_plan_keeps_its_new_merge_base`: after `--documentation-plan-moved` and `--apply`, the record's `base_cache` is the new path and `--plan` reports no conflict for the file.

**C3.** `--plan` reports an installed pre-commit or post-commit hook that calls an old tool path from `_LAYOUT_MOVES` (the old path exists until the move, so the test is "names an old path", not "missing"). The reader resolves `core.hooksPath` and worktrees, scrubs `GIT_*`, opens the hooks directory without following links, refuses linked hooks, caps the bytes read, and prints only the hook name, never its text. The message gives both sides of the move: before it, `install-precommit --uninstall` and `install-hook --uninstall` with the old tool; after it, install again with the new `dev/tools/intent.py`. It reads and changes nothing else. Tests: `test_plan_names_a_hook_calling_an_old_tool_path`; a linked hook is refused; a hook with escape bytes prints no text; a clean hook is not reported.

**C4.** `--apply` re-renders the module inventory block from the new roster by reusing `_prepare_module_discovery` and `_record_discovery_outputs`, writing only between the markers. It refuses, before any write, on marker errors and when removing an entry the adopter edited. Tests: a retired module leaves the block; an edited retired entry stops `--apply` with no file changed; text outside the markers is byte-identical.

**C5.** Item 4: the `--plan` message for the 0.8.1 move lists files that still hold the old documentation-plan path. The scan reads tracked files from `git ls-files` only, regular files only, text only, under a size cap, and prints names escaped; hits in lock-recorded files are listed apart as "the ordinary upgrade fixes these". Read-only. Item 5: `--full-list`, accepted by `--plan` and `--stage` only, makes the shared printer print every name; the six-name cut stays the default and no decision changes. Tests: `test_plan_lists_files_holding_the_old_plan_path` (tracked, untracked, linked, oversize, binary, name with escape bytes); `test_full_list_prints_every_name` and that `--apply` refuses the option.

**C6.** `install/UPGRADE.md`, by exact insertion, no rewrap: move the hooks check ahead of the first step that asks for a commit (item 2); replace the by-hand search sentence near the 0.8.1 move with a pointer to the `--plan` list (item 4); add the `.claude/skills` link steps: check it points at `.agents/skills`, remove it, run session-start (item 6); add a table of each 0.9.0 rule that moved out of an `AGENTS.md` section, old section to new home (item 7; the implementer builds it from the 0.9.0 and 0.8 `AGENTS.md`). Extend the promises line with one clause for the hooks order, the full list, the old skills link and the moved-rules table. Gates: `claim_check` (capture the exit code), `check_cairn.py`, `link_check.py`.

**C7.** Code review, then the named tests from a clean detached worktree at the C6 commit. No graph run, nothing over ten files without the Maintainer's approval of host, list and time.

## Scope check

The accepted proposal as written. Scope delta, per the Maintainer's Decision of 2026-12-02 ("Accept as proposed (Recommended)"): degraded; wontfix for chaining the three prep commits (#107 section 1), defer for a checker of citations of moved rules (#107 section 5). Not touched: the release commit ID work, the lockfile schema, any manifest.

## Shown working

Tests named in C1 to C5, each failing on the current code and run by name; prose gates for C6. For the Security Review: whether the C1 mapping, C4 re-render or C2 repoint can move, overwrite or follow a link to a file outside the target, and whether C3 and C5 read adopter files only as stated. Not checked: any graph, any host but this Mac; nothing was run while writing this plan. Independent scientific check: N/A.
