# Plan: Move the five project-settings files to `dev/.cairn/`

**Source proposal**: dev/proposals/archive/2026-12-09-claude-tool-settings-in-dev-cairn.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/conventions.md`, `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`

Standard tier (Decision 2026-12-09, "I accept the settings-move proposal"). No fallback to the old place in the working tree, no shim (standing direction: restructure now while adopters are few).

## Build summary

The five settings files that sit among the tools move from `dev/tools/` to `dev/.cairn/`, every reader finds them there through one helper, and the upgrader carries adopters across.

## What exists

Read at `5c3d51c67`; nothing was run.

- Five files at `dev/tools/` today: `content_scan_allowlist.txt`, `content_scan_residuals.txt`, `content_scan_roots.txt`, `prose_roots.txt`, `portable_security_policy.json`. Cairn's own `dev/release/portable_security_policy.json` is a separate file and stays.
- `dev/.cairn/` already holds the project's settings, so the destination exists.
- Layout moves already exist: `install/_scaffold/layout_catalog.py` rows (old `scripts/<name>`, new `dev/tools/<name>`) feed `_LAYOUT_MOVES` in `upgrade.py`. They keep an adopter's edits and rewrite the lock. Reuse them; add no move step.
- Readers find their file by sitting beside the tool (`content_scan_runner.py`, `run_portable_security_sweeps.py`). In an adopter layout `dev/.cairn/` is not a sibling, so one helper is needed. Step 1 checks whether an existing locator already does this before writing one.

## The work

1. **List every reader.** `git grep` each of the five names; write the list (reader, twin, module page, test, doc) in the closeout. Nothing later is sized before it exists. Line figures in the proposal (about 40 files) are a starting point only.
2. **Move and repoint.** `git mv` the five files to `dev/.cairn/` and the five template sources to the matching template place. Each reader and its twin gets the path from one shared helper (a function that returns `dev/.cairn/` from the tool's own folder), not hand-written joins. Change: `install/_scaffold/config.py` install entries, `layout_catalog.py`, `_is_project_sweep_policy` in `upgrade.py` (add the `dev/.cairn/` place, keep both old places; lines 1029 and 4448 use it; a missed path would stop an adopter's edited policy being kept), `content_scan.py`, `content_scan_runner.py`, `prose_diff.py`, `run_portable_security_sweeps.py`, `run_security_audit.py` and `run_security_verification.py` (both build `_TOOL_PREFIX + name`: change the prefix list, not a string swap), `dev/release/security_check.py`, and the template twins.
3. **`prose_diff.py` history.** Its list of historical places names `scripts/`, `dev/tools/` and `dev/.cairn/`, so a tree from before the move still reads. This is for old commits only; the working tree has one place and a missing file fails as a missing file does today.
4. **Layout moves.** Five existing rows (`layout_catalog.py` lines 87, 88, 89, 93 and 95; the proposal's "six" stays as history). Give each file two rows, one from `scripts/<name>` and one from `dev/tools/<name>`, both ending in `dev/.cairn/<name>`: a 0.7 adopter goes straight there, a v0.9.1 or v0.10.1 adopter moves one hop. Before committing, the implementer reads the `upgrade.py` lookup near line 5265 (`next(... r[5] == dst)`) and `_layout_blob`, and makes both handle two rows per new place. The stop when old and new both hold a file is a consistency check against a bad merge, not a security control.
5. **Two policies.** `dev/release/portable_security_policy.json` is untouched. The module page says which of the two same-named files is which (adopter: empty `fingerprints`; Cairn's: 26 entries naming its own history).
6. **Doctrine surface** (descriptive and deliberation layers per `dev/DOCUMENTATION_PLAN.md`; no change to `AGENTS.md`): `dev/modules/content-security.md`, `dev/modules/portable-security-sweeps.md` and twins, `dev/agent_collaboration.md` and twin, `docs/tool-usage.md`, `install/UPGRADE.md`, `install/DEPENDENCY_BUDGET.md`, `dev/release/README.md`, `dev/release/RELEASE_PROCESS.md`. `dev/release/evidence/` is not edited.
7. **Twins and lock.** Each commit refreshes twins and `dev/.cairn/cairn-lock.yml` rows. The `dev/.cairn/base/` copies are refreshed by their usual tool, never hand-edited. Commit by explicit path.

**Shared with group 3** (`dev/plans/2026-12-09-shared-helpers-group-3.md`, its implementer is editing the tree now). Files both plans touch: `dev/.cairn/cairn-lock.yml` (both refresh rows), the twin copies under `templates/modules/`, and `dev/PLANNING.md` (board rows). Group 3's code files (`_session/contained.py`, `exact_replace.py`, `_intent/`, `code_map.py`, `_meter/`, `_graph/`, `interpreter.py`, `handoff.py`, `board.py`, `git_read.py`) do not overlap this plan's readers by name. `tests/security/test_git_read_routes.py` is on the Step 1 list and is shared with group 3, which changes `git_read.py`; edit it after that group 3 step lands. Step 1 re-checks that against the final list; any code file found on both is named in the closeout and edited after its group 3 step lands. Before each edit run `intent.py list` and claim separately; take lock rows by re-reading the file at the tip, never from an old copy.

## Scope check

The same as the proposal; no change. Scope delta: preserved.

## Shown working

- Engine tests for the content scan, prose tools, sweeps and security stack, edited to the new paths.
- Layout-move tests from a 0.7, a v0.9.1 and a v0.10.1 layout, each with an edited file: the edit arrives at `dev/.cairn/`, the old path is gone, the lock is updated.
- Per reader, one test with the file present at the new path (read) beside one with it absent (fails loudly), so no reader fails loudly for the wrong reason.
- A `prose_diff.py` case reading a pre-move tree.
- A `_is_project_sweep_policy` case: an edited adopter policy at the new path is kept.
- `python tests/check_cairn.py` and `python dev/tools/link_check.py` for the prose changes. Test machinery is run by the implementer, not handed to the Maintainer.

## Plan review -- Claude Sonnet 5.5 (Internal) -- 2026-12-09

Verdict: **REVISE (minor)**: four fixes to the text, then ready for the Maintainer's yes. Read at `06581e669` against the tree: `git grep` of the five names, `layout_catalog.py` lines 60 to 100, `upgrade.py` lines 945 to 960, 4812 to 4830, 4866 to 4880 and 5265, `prose_diff.py` lines 188 to 200, `tests/security/test_git_read_routes.py`. I ran no test.

**Foundations.** (1) What already exists: the five layout rows and `_TOOL_PREFIX`. Both are covered. (2) Is the arc complete: yes once findings 1 to 3 are written. (3) Is there a simpler set: no; one helper plus the existing rows is the lighter route.

1. **"Edit the six existing rows ... and add `dev/tools/<name>` as an old place" (step 4) does not fit the row shape.** A row holds one old and one new place (`layout_catalog.py` lines 1 to 6 and 87 to 95). A v0.10.1 adopter's old place `dev/tools/<name>` needs a second row per file, so two rows share one new place. `upgrade.py` line 5265 takes the first row whose new place matches (`next(... if r[5] == dst)`), and `_layout_blob` (line 4930) matches each row against the historical revision's rows. Neither is shown to work with two rows per new place. Satisfier: step 4 says "two rows per file (one old `scripts/`, one old `dev/tools/`)" and names the line 5265 lookup as read and settled by the implementer before step 2 is committed. The 0.7 and v0.10.1 layout-move tests already in "Shown working" would catch a wrong choice, so no new test is needed.
2. **"Six existing rows" is five.** The rows are lines 87, 88, 89, 93 and 95: allowlist, residuals, roots, policy, prose roots. The proposal says six too, and the plan repeats it. Satisfier: write "five", or name the sixth file if I missed one (`git grep -n "scripts/content_scan\|scripts/prose_roots\|scripts/portable_security_policy" install/_scaffold/layout_catalog.py` gives five lines).
3. **Step 1's list misses two places that name the files.** `tests/security/test_git_read_routes.py` has ten hits (fixture trees at lines 406 to 447 and 567); the plan's "Shown working" names tests by area but not this one, and `git_read.py` is on group 3's list, so this is the likeliest place for the two plans to meet. Second, `dev/.cairn/base/dev/modules/content-security.md` and `portable-security-sweeps.md` carry the old names, and `dev/.cairn/base/` is a generated upgrade cache that step 6 does not mention. Satisfier: add the test file to step 2, and say in step 7 that the base copies are refreshed by the usual tool and never hand-edited (`install/UPGRADE.md` line 255).
4. **`_is_project_sweep_policy` (`upgrade.py` line 945) lists both old places and needs the new one added.** The plan names the callers (lines 1029, 4448) but its fix text says only "a missed path would stop an edited policy being kept". Satisfier: say the tuple at lines 950 to 953 gains the `dev/.cairn/` place for the policy file and keeps both old places, since an upgrade from v0.10.1 reads the old record. The planned "edited adopter policy is kept" case then covers all three.

Checked and fine: `prose_diff.py` `_POLICY_PATHS` and `_tree_roots` (lines 188 to 200) take a prefix list, so step 3's third place is a one-line change; `run_security_verification.py` and `run_security_audit.py` do build `_TOOL_PREFIX + name` (lines 354 to 356 and 120 to 122), so "change the prefix list" is right, though `run_security_audit.py` has no `scripts/` fallback; `dev/release/security_check.py` names only the release policy (line 921), which stays; the group 3 overlap paragraph is accurate on file names, and the only shared code surface I found is finding 3's test file.

**Briefing for the Maintainer.** The plan is sound and keeps the proposal's outcomes. Four wording gaps remain. The one that matters is that moving a v0.10.1 adopter needs two catalog rows per file, which the plan calls an edit; the upgrade tests it already lists would catch a mistake, but the implementer should read the lookup at line 5265 first.

**Not checked.** Any run or test; the 0.7 and v0.9.1 historical install maps; Windows.

## Implementation closeout -- Claude Sonnet 5.5 (Developer) -- 2026-12-09

Built as written. Two commits: `825c8f1f8` (steps 1 to 5, the move, helper, readers, layout rows, tests, lock) and the one that adds this closeout (steps 6 and 7, prose). Nothing pushed.

**Step 1: the reader list.** `git grep` of the five names, outside `dev/.cairn/base/`, `dev/release/evidence/` and archives, found these live uses. The proposal's "about 40 files" was mostly archives, which stay as history.

- Readers of the files (code): `content_scan.py` (allowlist default), `content_scan_runner.py` (roots, residuals), `prose_diff.py` (roots, prose roots, committed history), `run_portable_security_sweeps.py` (policy default), `run_security_audit.py` and `run_security_verification.py` (path lists), `upgrade.py` (`_is_project_sweep_policy`), `config.py` (five install entries), `layout_catalog.py` (five rows became ten). Each has a template twin under `templates/modules/` or `dev/tools/`; the three non-twin files (`config.py`, `layout_catalog.py`, `upgrade.py`) have none. `dev/release/security_check.py` names only the release policy and is unchanged.
- Docs: `dev/modules/content-security.md` and `portable-security-sweeps.md` with their template twins, `dev/agent_collaboration.md` and its template twin, `docs/tool-usage.md`, `install/UPGRADE.md`, `dev/release/README.md`. `install/DEPENDENCY_BUDGET.md` names the file without a path and `dev/release/RELEASE_PROCESS.md` names only the release policy, so neither changed.
- Tests: `test_prose_tools.py`, `test_git_read_routes.py` (shared with group 3's `git_read.py`; group 3 had finished, no overlap on the edited lines), `test_content_scan.py`, `test_portable_security_sweeps.py`, `test_security_check.py`, `test_security_stack.py`, `test_security_verification.py`, `test_upgrade_layout_migration.py`.
- Group 3 overlap: no code file on both lists. Group 3 had no active claim on any file I edited.

**How it is built.**
- One helper: `settings_dir()` in `repo_root.py` (twin `dev/tools/repo_root.py`) returns `<root>/dev/.cairn`. The existing locator already found the root, so it gained one function instead of a new file. `content_scan.py` finds it lazily, so importing the scanner still works from anywhere.
- `run_security_audit.py` and `run_security_verification.py` gain a `_SETTINGS_PREFIX` beside `_TOOL_PREFIX`; the three settings paths use it, the tool paths keep `_TOOL_PREFIX`.
- The five template sources stay in `templates/modules/team-gated/`: a source name is not an installed place, the layout rows' source column is unchanged, and existing stubs for `dev/.cairn/` files already live there.
- `prose_diff.py` lists `scripts`, `dev/tools` and `dev/.cairn` as places for the two manifests, and `scripts` and `dev/tools` for itself, for committed history only.
- Layout rows: each file has one row from `scripts/` and one from `dev/tools/`, both to `dev/.cairn/`. I read the `upgrade.py` code that uses the rows. The plan loop (`_layout_plan`) processes each row by its old path, and a row with no file at its old place is skipped, so two rows per new place work. `_layout_blob` matches each row against the historical revision's own old path, one row per revision. The `row[5] == dst` lookup (`_layout_heal_rendered`) reads only the new source, which both rows share. No code change was needed there.
- `_is_project_sweep_policy` lists the new place and both old ones.

**Verification** (Python 3.12 on macOS; every line was run in this tree):
- Test files run, each in full: `tests/security/test_prose_tools.py` (72 passed, 1 skipped before my added cases; the three added nodes then passed), `tests/test_content_scan.py` (177), `tests/test_portable_security_sweeps.py` (162 passed, 2 skipped, then the lock test passed after the lock refresh), `tests/test_security_stack.py` + `tests/test_security_verification.py` + `tests/test_security_check.py` (all pass; 10 and 9 skipped on this host), `tests/security/test_git_read_routes.py` + `tests/test_upgrade_layout_migration.py` (50). Eight files, under the ten allowed.
- New cases: a pre-move committed tree read from `dev/tools/` and from `scripts/` (prose_diff); `_is_project_sweep_policy` keeps an edited policy at all three places; the sweep runner reads the policy at `dev/.cairn/` and fails as a missing policy when it is absent; the installed scanner reads its allowlist from `dev/.cairn/`, quiet with a listed domain and flagging when the file is absent; a layout move from `scripts/` and from `dev/tools/` with an edit to each of two files (edit arrives at `dev/.cairn/`, old path gone, lock record at the new path).
- Not separate cases: the 0.7, v0.9.1 and v0.10.1 layouts are tested by old place (`scripts/`, `dev/tools/`); I did not build separate historical release trees, so v0.9.1 and v0.10.1 are covered only as "old place is `dev/tools/`".
- `python tests/check_cairn.py`: OK, 241 files, no issues (an advisory review-ID warning in `CHANGELOG.md` and one unused `scanner-check-allow.json` entry were there before). `python dev/tools/link_check.py`: OK. `claim_check.py` on the plan: exit 0.
- One test that was failing before my change is fixed: `test_direct_cut_sweep_uses_only_the_candidate_policy` lacked `repo_root.py` and `AGENTS.md` in its fixture (confirmed failing at HEAD in a scratch worktree, since removed).
- `test_security_stack.py::test_role_classification_runs_through_the_real_runner` expected the roots manifest's own URL to flag as an instruction. The manifest now sits under `dev/`, so its URL reads as prose; I changed the expected set and said why in the test. This is a behavior change in what the runner flags for the manifest, not a weakening: the manifest is still scanned.
- `test_source_runner_ignores_target_helper...` now passes the adopter's manifest paths to `audit()`. Without them the source runner's default would be Cairn's own manifest.

**Not run:** the full suite, the graph run, a Windows host, any `dev/.cairn/base/` refresh (those cache copies were already out of date with `dev/modules/`, last touched in August and November, and no tool run here regenerates them; I did not hand-edit them). The Maintainer-visible effect of the base copies being stale is unchanged by this plan.

**Notes.** The first commit's pre-commit check warned that `dev/.cairn/cairn-lock.yml` had no claim; I had missed that one claim. The lock was committed with only this plan's rows (re-keyed five rows, refreshed hashes for the five code files). `dev/release/evidence/` was not edited; two claim-check exemptions for its old path citations went into `dev/.cairn/claim-check-allow.json`.


## Code review -- Claude Sonnet 5.5 (Internal) -- 2026-12-09

Verdict: **ACCEPT**, with one minor wording finding that does not block. I read both commits (`825c8f1f8`, `ce1f71a1b`) against the tree and tried to find a reader, an upgrade path or a protected check the move left behind. I found none. Checks I ran myself, in this tree: `tests/test_upgrade_layout_migration.py`, `tests/security/test_prose_tools.py` and `tests/test_content_scan.py` (274 passed, 1 skipped); `python tests/check_cairn.py` and `python dev/tools/link_check.py` (both OK); `claim_check.py` on the plan (exit 0); byte comparison of every code twin (`content_scan.py`, `content_scan_runner.py`, `prose_diff.py`, `run_portable_security_sweeps.py`, `repo_root.py`: identical).

**What I tried to break, and what held.**
- **A missed reader.** I searched all non-archive text for the five names, then for the bare names (not only `dev/tools/<name>`). Every live hit is either on the closeout list or a prose mention that now says `dev/.cairn/`. The only other policy file, `dev/release/portable_security_policy.json`, is correctly untouched (`security_check.py` line 921).
- **Layout rows.** I loaded `LAYOUT_INSTALLS` and checked all five files: each has exactly two rows (`scripts/` and `dev/tools/`), both ending at `dev/.cairn/<name>`, with the same template source on both rows. The migration test exercises only two of the five files (`prose_roots.txt`, `portable_security_policy.json`); my check covers the other three by direct read, and the rows follow one pattern.
- **Edited policy kept.** `_is_project_sweep_policy` lists the new place and both old ones; the three-place test passes.
- **Protected-path classification.** `consumer.py` `_live` already excludes `dev/.cairn/`, so I looked for a guard that used to cover these files by living under `dev/tools/`. `_guard_source` only scans for surviving references to removed guards, so it is not affected.
- **Behavior change the closeout flagged** (`test_role_classification_runs_through_the_real_runner`, expected set loses `scripts/content_scan_roots.txt`). I called `_scan_urls_for_adopter_rel` directly: the roots manifest named under the old `dev/tools/` place and under `dev/.cairn/` both return `False` (URL detector off), under `scripts/` it returns `True`. So in the current `dev/` layout the manifest was already outside the strict URL scan before this change; the test fixture just seeds the tool under `scripts/`. Nothing that was flagged in a real 0.11 tree stops being flagged. The test edit is intended and honest.
- **Settings paths in the verification registries.** `_SETTINGS_PREFIX` is a fixed `dev/.cairn/` in `run_security_verification.py` and `run_security_audit.py`, while the tool prefix still follows the layout. That is right: settings move at upgrade, tools may still be at `scripts/` until the same upgrade.
- **Template-copy default.** Run from `templates/modules/team-gated/`, the scanner and sweep runner now read Cairn's own `dev/.cairn/` file, not a sibling template. The allowlist, residuals and policy are byte-identical to their templates (`cmp`), so nothing changes in practice. The roots and prose-roots files already differed before the move (the move was a pure rename).

**Findings.**

1. **Minor, wording.** The docstring of `_scan_urls_for_adopter_rel` (`dev/tools/content_scan_runner.py` line 480 to 485, and its template twin) says the roots manifest "stays enabled" for the strict URL detector. By my probe above that is false in the `dev/` layout (and was before this plan). The closeout's test comment ("the manifest sits in `dev/.cairn/`, so its URL reads as prose") is correct; the docstring is not. Satisfier: delete "the roots manifest," from that sentence in both twins and refresh the lock rows, or `wontfix` with the reason that it predates this plan. It does not change what the scanner does.

**Observations (no action needed).**
- The "Shown working" line asks for layout-move tests from 0.7, v0.9.1 and v0.10.1 layouts. The test covers the two old places (`scripts/`, `dev/tools/`), which is the only thing the rows distinguish; the closeout says so plainly. I agree that separate release trees would add nothing.
- The base cache copies under `dev/.cairn/base/` still carry old names and were not hand-edited, as the plan says. I did not check which tool refreshes them.

**Not checked.** The full suite, the graph run, a Windows host, and `tests/test_portable_security_sweeps.py`, `tests/test_security_stack.py`, `tests/test_security_verification.py` and `tests/test_security_check.py` (I relied on the closeout's report for those and read their diffs instead).

**Code review finding 1:** `guard`; the fix is the doc (the stale "roots manifest" phrase removed from the `_scan_urls_for_adopter_rel` docstring and its twin).

## Plan costs

Overall coverage is unknown. Recent attribution recovery was partial. 11852 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| code-review | claude-opus-5-5 | high | 12 | 872017.4 | none | unknown |
| 1-5 move settings files&#44; helper&#44; readers&#44; layout moves | claude-sonnet-5-5 | medium | 102 | 2819919.3 | none | unknown |
| code review | claude-opus-5-5 | high | 3 | 191643.4 | none | unknown |
| implement | claude-sonnet-5-5 | medium | 2 | 76756.4 | none | unknown |
| implement | claude-opus-5-5 | high | 1 | 67539.2 | none | unknown |
| plan | claude-sonnet-5-5 | medium | 12 | 191831.1 | none | unknown |
| plan review | claude-sonnet-5-5 | medium | 14 | 316295.2 | none | unknown |
| plan review | claude-opus-5-5 | high | 6 | 334725.8 | none | unknown |
| write plan | claude-opus-5-5 | high | 1 | 103381.8 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-claude-tool-settings-in-dev-cairn.md&#58; decision | claude-opus-5-5 | high | 1 | 95590.2 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-claude-tool-settings-in-dev-cairn.md&#58; review | claude-opus-5-5 | high | 10 | 888151 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-claude-tool-settings-in-dev-cairn.md&#58; write proposal | claude-opus-5-5 | high | 7 | 608044.2 | none | unknown |

Commits: 6 before the archive commit (changed the plan or name it).
