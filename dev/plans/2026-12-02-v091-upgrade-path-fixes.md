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

## Security Review -- Claude Opus (`claude-opus-5-5`, Security Review, plan stage) -- 2026-12-02

```
Reviewed commit: 989cc103 (plan file and install/ unchanged at ca932b9a)
```

**Tier**: heavy (the one Security Review, at the plan stage)
**Findings**: raised
**Verdict**: REVISE

Conclusion first: no chunk can write, move or follow a link outside the project, and C3 and C5 can read only what they state once findings 3 and 4 are folded in. Two findings block. C1 as written cannot make a 0.7 lock upgrade: the ancestry check still refuses it, and the plan does not say how to change that check. C4 writes a file outside the guards that `--apply` puts around every other write. I read the plan, the accepted proposal, `dev/rules/protected-surfaces.md`, `install/SAFETY.md`, and the code at 989cc103: `install/_scaffold/upgrade.py`, `layout_migration.py`, `layout_catalog.py`, `config.py`, `install.py`, `templates/skills/_lib/git_read.py` and `dev/tools/_intent/hooks.py`. I ran one read-only probe (Python 3.13.13, the `cairn` env): `installer_rows` on `v0.7.0:bootstrap/_scaffold/config.py`, checked against the `module:work-intents` and `module:test-graph` rows of `LAYOUT_INSTALLS`. I ran no test and no graph.

**Findings**

1. **Blocking. C1 moves the 0.7 refusal; it does not remove it.** `_layout_blob` (`upgrade.py:4558`) proves the old copy only when `(owner, src, dst, verbatim)` is in the historical revision's rows. The probe shows that all ten moved `work-intents` and `test-graph` rows are missing at `v0.7.0`. The same `(src, dst, verbatim)` is listed there under `module:coordination-tiers` or `module:testing-discipline`. Once the roster is mapped, every such row reaches `old_proved = False` and gets "unproved ancestry; reconcile the old copy before moving it". C1's own `v0.7.0` test would fail, and the low-tier implementer would then have to change the ancestry check, which no Security Review sees after this one. How to close it: add to C1 that, for the historical and comparison revisions only, `_layout_blob` accepts a row whose owner is a retired name that `_MODULE_SUCCESSORS` maps to the catalog row's owner. `src`, `dst` and `verbatim` must still match exactly, and the hash proof does not change. The lookup in the selected revision (`new=True`) stays exact. Add to "Safe because": the mapping is a constant in Cairn's installer, never lock data, so lock and profile data still cannot add a row (`layout_catalog.py` docstring; `install/SAFETY.md` "Cairn's catalog and verified source establish ownership"). Also, the plan says "the lock the step writes names `work-intents` and `test-graph`". The code writes `lock["modules"]` back only inside `if restore:` (self-host). Drop that sentence, because the ordinary `--apply` already renames the roster at `:4263`, or write the roster and test it.
2. **Blocking. C4 writes outside `--apply`'s edit guards.** At `--stage`, the adopter's dev/modules/README.md is review-only (`_render_review_inventory`, `:1731`). `--apply` has three guards: the since-stage snapshot (e), the expected-absent check (e2) and the unsaved-edit check (f) (`:4115-4160`). All three cover only `staged_meta`. So an apply-time re-render of a file that was not staged skips all three, which breaks the `install/SAFETY.md` promise "The edit check beside it". Reusing `_prepare_module_discovery` as it stands also adds three behaviours. It refuses when `dev/PLANNING.md` is missing (`:2398-2400`), which is a new upgrade refusal with no threat behind it. It creates a missing inventory from the template (`:2418-2426`), a write the adopter did not ask for. And `succeed_retired_modules` alone keeps `fold-back-ledger` and `lifecycle-metrics`, which `_render_review_inventory` (`:522-523`) leaves out. How to close it: render the new inventory at `--stage` into the staged files. Then the exact swap and all three guards apply, and `--apply` stays a swap. This lighter mechanism delivers the same outcome. If the work stays in `--apply`, add the file to the snapshot and the unsaved-edit check. Render it before the first swap, from the staged bytes when the file is staged. Skip it, and say so, when the board or the inventory is absent. Use `_render_review_inventory`'s retired filter. Either way, add a test: an uncommitted edit to the adopter's dev/modules/README.md stops `--apply` and changes nothing.
3. **Non-blocking. C3 needs four exact statements.** (a) Find the hooks folder with the separate query in shipped `hooks.py` `_git_hooks_path`: the selected Git, a neutral folder, `HOME` and `XDG_CONFIG_HOME` only, a timeout, no input. Do not use the installer's `run_git`. It forces `core.hooksPath` to the null device (`git_read.py:495-496`), so the check would never find a hook, and it would say nothing about that. The test sets a custom `core.hooksPath`. (b) Installed hooks name the tool by an absolute path (`_intent_tool_path`), and a text search for `tools/intent.py` also finds `/repo/dev/tools/intent.py`. That would report a working hook after the move, the proposal's own "signal the change is wrong". Match whole shell words against `<toplevel>/<old>`, `<old>` and `-m tools.intent`, the forms `_old_block_matches` already lists. Add the case "a hook calling `dev/tools/intent.py` is not reported". (c) The check must never go quiet. A hook it cannot read (linked, oversize, not regular, folder unresolved, no Git) prints "could not check <name>; check it by hand". It never changes the exit code, so C3 adds no refusal. (d) "What exists" says `hooks.py` is not shipped. It is: `templates/modules/team-gated/_intent/hooks.py` is byte-identical (`cmp`) and installs with `work-intents` (`install/SAFETY.md:183`). Not importing the adopter's copy is still right, because that copy is adopter-controlled code. Give that as the reason. The 0.9.1 tool's `install-hook --refresh` and `install-precommit --refresh` already rewrite old `tools/intent.py` blocks in place. The after-move step can name them, and the before-move uninstall may then be unneeded.
4. **Non-blocking. C5 should name its read path, and one label is wrong.** List files with `git ls-files -z` through `run_git`, which turns `core.fsmonitor` off. A result that is not `completed` prints "could not list; search by hand (step 2)". Read each file through `_assert_safe_write` and `_read_regular_bytes`, and skip and name a file that fails. That way a tracked path whose parent folder is now a link out of the project, or a FIFO, is never read and never stalls the scan. Skip gitlinks. Add the linked-folder and FIFO cases to the test. The label "the ordinary upgrade fixes these" is wrong for slot text. A hit inside a `cairn:slot` region of a lock-recorded file is adopter text that upgrade keeps (`install/UPGRADE.md:125`), and that case is #107 s8 itself. Label those hits "slot text: yours to edit".
5. **Non-blocking. C2 should define "moved".** Three known kinds of record have a `base_cache` that is not `base/<dst>`: the documentation plan; the renamed vendor wrapper (`:971`, whose `dst` `--apply` rewrites at `:4279-4289` while the new base lands at `base/<wrapper>`); and recovered caches (`:4276`). Repoint only when this apply copied `new-base/<rec["dst"]>` (record the set in the `:4190` loop). Derive the path as `f"{_BASE_CACHE_REL}/{rec['dst']}"`, as `:4333` does, never from stage data. Skip a record that a recovery item updated in this apply. Repoint before the `base_hash` refresh at `:4293`, and hash the file through `_contained_lockfile_path` and `_read_regular_bytes`, not `read_bytes`. Say whether the wrapper is in scope. Adopters who already applied 0.9.0 get one merge against the 0.8 base before the repoint. Say so in C6 or the closeout.
6. **Small.** (a) C3 and C5 add the installer's first reads of adopter files that the lock does not record, and C3's read may be outside the project through `core.hooksPath`. `protected-surfaces.md` puts the security details of this surface in `install/SAFETY.md`, so add one sentence there that names both reads and says they print names only. (b) `test_the_steps_read_the_same_everywhere` pins UPGRADE.md's five-step block to `_DOCPLAN_STEPS`. The sentence C6 replaces is the one at `:125`, not step 2.

**The plan's security questions.** C1 and C2 cannot move or write outside the project. Moves go through `LayoutTransaction`, and every `dst` and `base_cache` passes `_check_lockfile_paths` first. C4's path is a constant behind `_assert_safe_write` (`:2395-2397`); its fault is finding 2, a guard skipped inside the project. C3 and C5 read only what they state once findings 3 and 4 are in.

**What remains uncertain.** I did not build a 0.7 lock or run C1's path. The probe covers only the owner mismatch. I did not check that `--refresh` recognises the 0.7 pre-commit form. I assumed, without testing, that `rev-parse --git-path hooks` runs no program the project's config names. Shipped `hooks.py` makes the same call.
