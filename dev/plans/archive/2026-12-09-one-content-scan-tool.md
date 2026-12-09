# Plan: One content-scan tool (merge `content_scan_runner.py` into `content_scan.py`)

**Source proposal**: dev/proposals/archive/2026-12-09-claude-one-content-scan-tool.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/conventions.md`, `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`

Heavy tier (Decision 2026-12-09, "I accept the content_scan merge"). The settings move it waited on is archived (`587e11e23`), so the `dev/.cairn/` paths are already in both files. Group 3 of the shared helpers (`dev/plans/archive/2026-12-09-shared-helpers-group-3.md`) is still implementing; see "Files shared with group 3".

## Build summary

Cairn ships one content-scan tool, `content_scan.py`, with the runner's audit pass as a mode, and the runner file is gone.

## What exists

Read at `beee69b6b`; nothing was run.

- `content_scan.py` (933 lines): the pattern scanner and `main`. Standard library only. `tests/check_cairn.py` imports it as a library.
- `content_scan_runner.py` (691 lines, twin identical): the audited set, the reviewed-residual baseline, the `0/1/2/3` exit, and `--dispatcher` (exit `0/10/20` plus the `cairn.security.capability-result.v1` JSON). It loads the scanner by path (`_load_content_scan`, line 490) and `git_read.py` at import (`_load_verified_git_read`, line 103).
- Callers of the runner by name (from `git grep`): `run_security_audit.py` (twin only; lines 14, 99, 120, 193, 826, 829, 857), `run_security_verification.py` (twin only; registry entry line 340), `install/_scaffold/config.py` (1781), `layout_catalog.py` (93), `dev/.cairn/cairn-lock.yml` (607), `dev/release/RELEASE_PROCESS.md` (79), `install/SAFETY.md` (189), both `content-security.md` pages and the generated `dev/.cairn/base/` copy, the roots and residuals files and their twins (comments), and tests in `tests/test_security_stack.py`, `tests/test_security_verification.py`, `tests/test_reference_scripts.py`, `tests/security/test_git_read_routes.py`.
- The upgrader already has a retired-file route: `_RETIRED_INSTALLS` in `install/_scaffold/config.py` (line 596) and `upgrade --remove-retired`, which deletes a copy only when its bytes match a listed digest. Reuse it; build no new upgrader path.

## The work

One commit per step; exact replacement; no shim; each commit refreshes twins and lock rows.

1. **Before.** Record the commit, then save to the scratchpad the old pair's exit and the full flag list (path, line, pattern id, fingerprint) for the audit and for `--dispatcher` (exit and JSON), and `content_scan.py` on a fixture batch. After step 3 the merged tool must give the same list on the same audited bytes (S5); if group 3 lands audited text in between, retake step 1. Name collisions between the two files' helpers are read for here (the proposal left that unmeasured).
2. **Merge the code (`content_scan.py` and its twin).** Move the runner's code in by exact replacement: the audit mode as `--audit`, and `--dispatcher` with its `0/10/20` mapping and JSON unchanged. Plain `content_scan.py <files>` is unchanged. **Argument matching (S1):** `--audit` and `--dispatcher` match the whole argument list (`["--audit"]`, `["--dispatcher"]`) before normal option parsing; any other list that names either mode (for example `--audit --no-urls`) is a usage error, exit 2, and scans nothing. **Exits per mode (internal 4):** plain 0/1/2, audit 0/1/2/3, dispatcher 0/10/20; each keeps its old meaning and the module page states the `2` of each mode from the old text. **Import-time setup (S3):** the runner's `repo_root.py`, root, tool-folder and settings paths are computed on first use in audit or dispatcher mode only, and the functions that took them as defaults take `None`; importing `content_scan.py` runs no sibling file. `_load_content_scan` goes (the code is local now). `git_read.py` loads lazily, in audit and dispatcher mode only, through the same verified load as today (R2); the result is kept in a module variable and the load never reads or fills `sys.modules` (S2). A name clash is renamed in the moved code, never in the scanner's existing names. `content_scan_runner.py` stays until step 5, so each commit runs.
3. **Dispatcher registry (`run_security_verification.py` twin).** Only `runner_repository_path` changes, to `content_scan.py`; the digest is over the merged file; the `content_scan.py` line leaves `additional_immutable_paths` in the same edit, because the registry refuses a runner path repeated there and would fail on import (internal 1); the roots, residuals, allowlist and `git_read.py` lines stay; the argv, accepted exits and JSON schema do not change (R1). This is a registry change, so the Security Review reads this step first.
4. **Audit and its roster (`run_security_audit.py` twin).** `_RUNNER` and `_load_runner` point at `content_scan.py`; the `_MODULE_APPARATUS` roster (lines 118 to 120) drops the runner row; `_load_runner` still matches the lock row by `dst` and now also checks the loaded module has the audit entry point, so a merged file without it, or with a hash that does not match its lock row, is DEGRADED (R4). The missing-file fail-closed check stays.
5. **Delete and re-list.** Delete the runner from `dev/tools/` and its `team-gated` template; drop the `config.py` entry (1781); keep the runner's `layout_catalog.py` row (the `evolution_infer` precedent: retirement is carried by `_RETIRED_INSTALLS`, no new row kind); add one `_RETIRED_INSTALLS` row per `(src, dst)` pair a release shipped (`scripts/` and `dev/tools/`), each with its digests from `git log` on the template (internal 3). Lock row (607) goes.
6. **Upgrade (R5, internal 2, S4).** The existing `--remove-retired` route is used as it is: an unedited runner is removed; an edited one is kept and named, its lock record kept, and the upgrade continues (nothing loads it after step 4). No new refusal and no forwarding stub; the closeout states which of these the code does.
7. **Callers and prose.** `tests/check_cairn.py` where it composes the scanner (only if it names the runner); `dev/release/RELEASE_PROCESS.md` line 79 becomes `content_scan.py --audit`; both `content-security.md` pages, the generated `dev/.cairn/base/` copy (refreshed by its usual tool), the roots and residuals files and twins (comments, hash-locked, so the lock rows are refreshed in the same commit, R6), `install/SAFETY.md`, `install/UPGRADE.md`, `CONTRIBUTING.md`, `dev/modules/security-review.md` and twin, `CHANGELOG.md`. Doctrine surface: descriptive and deliberation layers only; none in `AGENTS.md` or `docs/methodology/`.
8. **Tests, repointed.** The files named above change to the merged tool; each asserts what it did. Three security tests move with the code and keep their refusals; none is cut (S2): `test_real_audit_binds_helper_before_injection` (its fixture anchors on the new `git_read.py` load site; the load still comes after the preflight hash check and before any scan), the `cache_marker` wrapper in `_run_installed_audit` (names `content_scan.py`; also guards that the delayed load never touches `sys.modules`), and `test_preflight_requires_complete_apparatus_for_installed_module` (drops and tampers `content_scan.py`'s lock record). New: (a) exits one case each, per mode (plain 0/1/2, audit 0/1/2/3, dispatcher 0/10/20), plus `--audit --no-urls` exits 2 and scans nothing; (b) plain scanning works with `git_read.py` absent, and importing `content_scan.py` runs no sibling file; (c) a mixed tree (merged file without the audit mode, or hash not matching its lock row) makes the audit DEGRADED; (d) the dispatcher through the registry against the merged file gives the same exit and JSON as step 1; (e) upgrade tests from the oldest layout the plan supports (the `scripts/` one, or the oldest named in the closeout as not supported) and from v0.10.1: unedited runner removed, edited runner kept and named, upgrade continues.

## Files shared with group 3

Group 3's implementer is editing these in this tree, so this plan's commits that touch them wait for its commit and re-read at the tip: `dev/tools/git_read.py` and its twin (group 3 adds `read_hooks_path`; this plan only loads the file, so the digest the audit checks must be read after group 3 lands), `dev/.cairn/cairn-lock.yml` (both refresh rows), `install/SAFETY.md`, `CHANGELOG.md`, and `tests/security/test_git_read_routes.py` (group 3 edits near lines 720 to 790; this plan near lines 15 and 402 to 420). `install/_scaffold/config.py` is named by group 3 only as a reader. Check the intent log before each edit.

## Scope check

Same as the proposal: preserved, nothing either tool does is dropped. Additions the proposal listed only as "the plan lists them": the data files and their twins (R6), and the `_RETIRED_INSTALLS` row.

## Shown working

`tests/test_security_stack.py`, `tests/test_security_verification.py`, `tests/test_reference_scripts.py`, `tests/security/test_git_read_routes.py` and the new cases in step 8. Signals it is wrong: an exit code or the flag list differs from step 1 on the same audited bytes; an adopter's audit stops failing closed when the file is missing.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../../DOCUMENTATION_PLAN.md):
cross-cutting prescription → governing layer (`AGENTS.md`);
deliberation about what to build → deliberation layer (`dev/`);
description of the software as it is → descriptive layer (`docs/`). A
plan's *Scope* must name the doctrine-surface touched (or an explicit
"no doctrine surface").
<!-- cairn:end documentation-tier-home -->

Prose gates: `python tests/check_cairn.py` and `python dev/tools/link_check.py`. Not run by this plan's author: anything; Windows and Linux are not run.

## Implementation closeout -- Claude Sonnet 5.5 (Implementer) -- 2026-12-09

**Result.** The merge is done and works; one upgrade path it breaks is open and needs the Maintainer's word. `content_scan.py` has `--audit` and `--dispatcher`, the runner and its template are deleted, the dispatcher registry and the Python audit load `content_scan.py`, and the retired-install rows are in. Commits, in order: `c43602c99` (step 2), `e16df4eaa` (3), `a59e023b7` (4), `60a0c9680` (5), `417551c17` (7), `6b3cf5548` (8). Step 6 needed no code (see R5).

**Measured.** Step 1 was taken at `e0ce5da0a`. On the Cairn tree the old audit and `--dispatcher` both exited 0 over 206 files with no flags. On a planted fixture project (four flags) the old runner and the merged `--audit` gave the same exit (1), the same output (apart from the word "runner" now reading "audit"), the same four-flag list (path, line, pattern id, fingerprint), and `--dispatcher` gave exit 10 with the same JSON; a plain scan of the same three files gave the same exit (1) and lines. Tests on the Mac, Python 3.13, only: `test_security_stack.py`, `test_reference_scripts.py` and `security/test_git_read_routes.py` 161 passed, 1 skipped; `test_security_verification.py` and `test_content_scan.py` 290 passed (before the one added case, which passed alone); `test_upgrade_layout_migration.py` 23 passed; the new retired-files case 1 passed, 1 expected failure. `claim_check` returned 0 on every prose file I edited and on this plan; `link_check` was clean.

**R5 (what the upgrade does).** Existing `--remove-retired` route, unchanged: an unedited runner is deleted and its lock record cleared; an edited one is kept and named, its lock record kept, and the step exits 0. No new refusal, no stub. For the `dev/tools/` copy, `upgrade --plan` then still runs. For the `scripts/` copy it does not (first item below).

Remaining: an old project whose lock still records `scripts/content_scan_runner.py` (v0.3.0 to v0.7.0 layout) cannot stage an upgrade. The kept `layout_catalog.py` row still maps that path to a runner file in `dev/tools/` that no release ships now, so the layout step stops with "no verified destination in the selected Cairn revision". Three existing tests fail on it: `tests/test_upgrade.py::test_a_07_lock_with_old_module_names_upgrades` and `::test_a_07_install_whose_lock_names_a_later_release_still_stages[v0.8.1]` and `[v0.9.0]`; the new test's `scripts/` case is a strict expected failure for the same reason. Step 5's "keep the row" was the plan's reading of the `evolution_infer` precedent, but that row is skipped only because its whole module is retired (`_RETIRED_LAYOUT_MOVES` in `upgrade.py`), which does not hold for a file inside a live module. Two ways to close it: drop the runner row from `layout_catalog.py` (a named file; this narrows an installer allowlist and departs from step 5, so I did not do it), or make `_RETIRED_LAYOUT_MOVES` skip a row whose new file is gone (`upgrade.py`, not named by this plan). Home: the Maintainer's word on which; then the expected failure comes off and the three tests are re-run.

Remaining: files that still name the runner and that this plan does not name, left unchanged: `dev/PLANNING.md` (the board row), `dev/measurement/consumer.md` (a dated record), `dev/release/evidence/secrets-scan-review-2026-11-23.md` (a dated record; `python tests/check_cairn.py` fails on its cited path, with no other failure left after this plan's own citation was reworded), and the open proposals `dev/proposals/2026-12-09-claude-drop-the-run-prefix-from-security-tools.md` and `dev/proposals/2026-12-09-claude-pin-repo-root-in-security-checks.md`. Home: the Maintainer's word (an allow entry in `dev/.cairn/scanner-check-allow.json`, or a wording change in each file).

Remaining: the generated copy `dev/.cairn/base/dev/modules/content-security.md` still describes the runner. Its lock row is marked `unrecoverable_base` and no command rewrites it; I left it. Home: the next upgrade of an adopter writes its own base copy; Cairn's own copy is stale before and after this change.

Remaining: not run on any host: Windows, Linux, the whole suite, `test_upgrade.py` beyond the `-k` cases above, the full oldest-layout upgrade from v0.3.0 (only the removal route for its runner digest is covered). The `repo_root.py` unchecked-load point from the Security Review stays outside this plan; its home is the live residual register line in `dev/strategy/2026-08-05-codex-security-strategy.md`.

Lock rows were refreshed with the maintained `upgrade --finalize <path>`; it also writes a `base_hash` on the rows it advances, as it does for other customized rows.

## Plan costs

Overall coverage is unknown. Recent attribution recovery was partial. 12340 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| code review | claude-sonnet-5-5 | medium | 16 | 326508.9 | none | unknown |
| code review | claude-opus-5-5 | high | 5 | 336753.8 | none | unknown |
| 8 | claude-sonnet-5-5 | medium | 51 | 1764636.9 | none | unknown |
| implement | claude-opus-5-5 | high | 5 | 326696.2 | none | unknown |
| 7 | claude-sonnet-5-5 | medium | 16 | 435986.1 | none | unknown |
| 5 | claude-sonnet-5-5 | medium | 16 | 409674 | none | unknown |
| 4 | claude-sonnet-5-5 | medium | 2 | 42736 | none | unknown |
| 3 | claude-sonnet-5-5 | medium | 9 | 166933.5 | none | unknown |
| 2 | claude-sonnet-5-5 | medium | 19 | 421852.2 | none | unknown |
| implement | claude-sonnet-5-5 | medium | 10 | 274082.7 | none | unknown |
| plan review | claude-opus-5-5 | high | 9 | 727998.6 | 54.2 s | unknown |
| revise plan | claude-sonnet-5-5 | medium | 3 | 57231.7 | none | unknown |
| write plan | claude-sonnet-5-5 | medium | 23 | 499355.8 | none | unknown |
| plan-review | claude-sonnet-5-5 | medium | 16 | 339472.1 | none | unknown |
| write plan | claude-opus-5-5 | high | 4 | 294914.2 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-claude-one-content-scan-tool.md&#58; decision | claude-opus-5-5 | high | 5 | 283942.6 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-claude-one-content-scan-tool.md&#58; review | claude-opus-5-5 | high | 7 | 399854.6 | none | unknown |
| dev&#47;proposals&#47;2026-12-09-claude-one-content-scan-tool.md&#58; write proposal | claude-opus-5-5 | high | 3 | 168842 | none | unknown |

Commits: 15 before the archive commit (changed the plan or name it).

## Plan review -- Claude Sonnet 5.5 (Internal) -- 2026-12-09

Verdict: **REVISE**: one finding would break the dispatcher at import, two describe an upgrade behavior the code does not have, then the plan is ready for the Security Review. Read at `1ffc91e9e` against the tree: `run_security_verification.py` (template) lines 296 to 306 and 336 to 360, `run_security_audit.py` lines 95 to 130, `content_scan_runner.py` lines 86 to 120 and 486 to 500, `content_scan.py` lines 163 to 185 and 886 to 929, `config.py` lines 592 to 625 and 1770 to 1790, `layout_catalog.py` lines 1 to 12 and 116, `upgrade.py` lines 820 to 900, 3272 to 3330 and 4150 to 4175, `git ls-files` for the twins. I ran no test and no probe.

**Foundations.** (1) What already exists: the retired-file route (`_RETIRED_INSTALLS`, `--remove-retired`) and the `evolution_infer.py` rows are the right precedent, and the plan names the route; findings 2 and 3 are where it departs from that precedent. (2) Is the arc complete: not yet; findings 1 to 3 are missing from steps 3, 5 and 6. (3) Is there a simpler set: the eight steps are about right; step 8's five new cases are each tied to a promise, and I would cut none.

1. **Step 3 ("Only `runner_repository_path` changes") makes the registry fail on import.** The `content-security` entry lists `content_scan.py` in `additional_immutable_paths` (template line 354), and `RegistryEntry.__post_init__` raises `ValueError("additional_immutable_paths repeats the runner path")` when the runner path is in that tuple (lines 302 to 303). Once the runner path is `content_scan.py`, the module cannot load, so every adopter's dispatcher is down, not just this leg. Satisfier: step 3 says the `content_scan.py` line leaves `additional_immutable_paths` in the same edit; the roots, residuals, allowlist and `git_read.py` lines stay; and case 8(d) runs through the real registry (as already written) so an import error shows at once.
2. **Step 6 and case 8(e) ("Edited: the upgrade stops ... nothing is replaced") describe a new refusal, not the existing route.** `_cmd_remove_retired` keeps a copy that matches no shipped digest and says so ("a kept file is not an error", lines 3272 to 3330); `_classify_retired_records` calls it `matches-none` (line 840). Nothing in that route stops an upgrade, and the plan also says "build no new upgrader path". `agent_collaboration.md` > "Review rules" asks, for any new refusal in the upgrade path, for the attacker, the input, the harmful action and a distinguishing test; the plan gives none, and I can name none (an edited runner is the adopter's own file and nothing loads it after step 4). Satisfier: rewrite step 6 and 8(e) to the existing behavior: unedited runner removed, edited runner kept and named, lock record kept, upgrade continues; R5 then reads "the implementer states which of those the code does today". If the Maintainer wants a stop, that is a new refusal and needs the analysis first.
3. **Step 5's catalog and retired rows do not match the precedent the plan cites.** (a) `layout_catalog.py` has no "removal row" kind; its stated promise is "a source that exists under the templates", yet the `evolution_infer.py` row (line 116) stays after its template was deleted, with its retirement carried only by `_RETIRED_INSTALLS`. Satisfier: say the runner's existing catalog row stays (no new row), or name the row shape being added. (b) `evolution_infer` has two `_RETIRED_INSTALLS` rows, one per place a release installed it (`dev/tools/` and `tools/`). The runner was installed at `scripts/` and `dev/tools/` in earlier releases (catalog line 93 and `config.py` line 1781; `git log -S"scripts/content_scan_runner"` finds the move), and `_classify_retired_records` matches `(src, dst)` exactly (line 857). Satisfier: step 5 says one row per `(src, dst)` pair a release shipped, with the digests for each, and 8(e) covers the oldest layout the plan claims to support, or names the oldest it does not.
4. **Exit-code space is merged without saying how.** Plain `content_scan.py` returns 0, 1 or 2 (main, lines 904 to 929); the runner returns 0, 1, 2 or 3, and `--dispatcher` returns 0, 10 or 20. Step 8(a) asks for "0/1/2/3 one case each" without naming the mode, and 2 can mean different things in each. Satisfier: 8(a) says "per mode" and the module page states that `2` is a usage or scan error in plain mode and the audit's meaning in audit mode, taken from the old text, not renamed.
5. **Small drift in "What exists".** `content_scan.py` is 933 lines and the runner 691 (`wc -l`), not 924 and 690; line 20 says the runner is "identical" to its twin, which `cmp` confirms. Satisfier: correct the two numbers or drop them; nothing depends on them.

Checked and fine: the twin list (only templates carry `run_security_audit.py` and `run_security_verification.py`; `dev/tools/content_scan.py` and its template are identical by `cmp`); the scanner already runs `repo_root.py` at import, so merging the runner's path setup adds nothing new to library use by `tests/check_cairn.py`; the lazy `git_read.py` load in step 2 is needed because the runner binds it at import (line 117); the Security Review reading step 3 first is right, since finding 1 sits there.

**Briefing for the Maintainer.** The merge is sound and delivers every outcome. One step as written would take the dispatcher down at import, and the upgrade step promises a stop the code does not do; both are wording fixes with a named closing text. After they land, the plan is ready for the Security Review.

**Not checked.** Any run or test; the digests of the older releases' runner copies; the 0.7 and v0.9.1 layouts; Windows and Linux.

## Security Review -- Claude Opus 5.5 (Internal Security Reviewer) -- 2026-12-09

Verdict: **REVISE**, on two short additions (S1, S2); the merge itself adds no new place where outside input enters, and it slightly narrows what runs unchecked. Read at `39fa06a48`: this plan, the proposal, the Internal review above, `content_scan_runner.py` (all), `content_scan.py` lines 160 to 185, 365 to 390 and 820 to 933, `repo_root.py`, `run_security_verification.py` (template) lines 104 to 135, 255 to 360, 480 to 575 and 761 to 935, `run_security_audit.py` (template) lines 1 to 30, 88 to 125 and 819 to 865, `config.py` lines 590 to 630, and the runner tests in `tests/test_security_stack.py` (lines 325 to 400, 1035 to 1100, 1205 to 1255) and `tests/security/test_git_read_routes.py` (lines 400 to 425). No test, run or probe. Internal findings 1 to 5 are not repeated; I agree with all five, and S4 answers the security side of finding 2.

What the merge does to the trust boundary, by reading. The dispatcher (the program that launches each security check as a child process) today checks the hash of five files before it launches the runner: the runner, `content_scan.py`, the roots, residuals and allowlist files, and `git_read.py`. After the merge it checks the same bytes minus the runner, and launches `content_scan.py` with the same single argument `--dispatcher`, under `python -I` (line 771), with the same accepted exits and result check. In the audit, `_load_runner` already compiles the runner from bytes it has hash-checked; the runner then reads `content_scan.py` from disk a second time (`_load_content_scan`). After the merge that second read is gone, so the scanner code runs from the checked bytes. No new input, source or command is added.

**[S1] The audit and dispatcher modes must keep refusing extra arguments.** Today the runner accepts exactly two command lines: no arguments (the audit) and `--dispatcher` alone; anything else stops with a usage error (runner `main`: `if argv: raise SystemExit(...)`). `content_scan.py` takes `--allowlist <file>` and `--no-urls`. If step 2 adds `--audit` and `--dispatcher` as ordinary `argparse` options, `content_scan.py --audit --allowlist <any file>` or `--audit --no-urls` becomes a valid audit. Plausible failure: a CI line or an agent adds `--no-urls` to quiet a URL finding, and the audit prints its usual audited-set summary and exit 0, with the URL detector off. The allowlist is a hash-checked policy file in both the dispatcher's list and the audit's preflight roster; a command-line allowlist skips that check. This is an existing refusal, so it is kept, not newly justified. Closes it: step 2 says each mode is matched as the whole argument list (`["--audit"]`, `["--dispatcher"]`) before `argparse` runs, as the runner does now, and any other list that names either mode is a usage error (exit 2). Case 8(a) carries it: `--audit --no-urls` exits 2 and scans nothing.

**[S2] Name the security tests whose repoint is easy to get wrong.** Step 8 says the tests "change to the merged tool; each asserts what it did", which is right. Three of them are tied to the runner's current layout and will fail on the merge for reasons that are not bugs, which invites deleting them. A deletion in these files is a cut that needs a Security Review (`dev/rules/protected-surfaces.md`). (a) `test_real_audit_binds_helper_before_injection` and its fixture (`tests/test_security_stack.py` line 345) assert that the line `_GIT_READ = _load_verified_git_read()` occurs exactly once, and insert a marker after it. Step 2 moves that line into the audit path, so the fixture must anchor on the new load site; the promise it guards, that `git_read.py` is loaded only after the preflight checks its hash and before any file is scanned, stays. (b) The `cache_marker` wrapper in `_run_installed_audit` (line 386) plants a fake `_cairn_verified_git_read` module in `sys.modules` and forbids re-reading the runner's source; it must name `content_scan.py`. This one also guards the lazy load: a lazy load that looks in `sys.modules` before loading by path would run the planted module. (c) `test_preflight_requires_complete_apparatus_for_installed_module` (line 1043) drops the runner's lock record and tampers the file; with the runner gone it moves to `content_scan.py`. Closes it: step 8 names these three and says each keeps its refusal; step 2 says the lazy load keeps the result in a module variable and never consults or fills `sys.modules`.

**[S3] Minor. The runner's other import-time setup comes along too, not only `git_read.py`.** The runner, on import, runs `repo_root.py` and resolves the project root, tool folder and settings paths (lines 90 to 100); several functions use those values as default arguments (`load_audit_roots`, `audited_text_files`, `run_content_scan`, `audit`), so a verbatim move runs them whenever `content_scan.py` is imported. A correction to the Internal review's "checked and fine" note: the scanner does not run `repo_root.py` at import today; it runs it on the first scan that has no allowlist (`_default_allowlist`, line 373). The security cost is small, since that library use already runs the same file one call later, but an import outside a known Cairn place now fails before any scan. Closes it: step 2 computes these values on first use in audit or dispatcher mode, like `git_read.py`, and the functions take `None` defaults; case 8(b) is then "importing `content_scan.py` runs no sibling file".

**[S4] On Internal finding 2: no threat needs the new upgrade stop.** Every partial state I can construct fails closed or works. New registry with an old `content_scan.py`: the hash differs from its lock row and the leg is DEGRADED before launch; with a stale lock row as well, the old scanner rejects `--dispatcher`, prints nothing on stdout, and the leg is DEGRADED. New audit with an old scanner: R4's check makes it DEGRADED. Old audit after the runner is deleted: its missing-runner branch fails closed (lines 855 to 859). An edited runner kept on disk is loaded by nothing after step 4. So the existing keep-and-name route is enough on the security side; this review asks for no stop.

**[S5] Minor. Compare the flag list, on fixed bytes.** The plan's wrongness signal is "an exit code or flag count differs from step 1 on the same tree". A count can match while one flag replaces another, and group 3 is committing audited prose (`CHANGELOG.md`, `install/SAFETY.md`) in this tree, so "the same tree" can drift between step 1 and the check. Closes it: step 1 records its commit and the full flag list (path, line, pattern id, fingerprint) for both modes; the check after step 3 compares that list on the same audited bytes, and retakes step 1 if group 3 lands audited text in between.

**Outside this plan, for the Maintainer to route.** `repo_root.py` runs, unchecked, before any hash check in both the dispatcher's child (runner import) and `run_security_audit.py` (its own import, line 95); it is in neither the dispatcher's list nor the preflight roster. The merge neither causes nor worsens this.

**Foundations** (one line each):

1. **What already exists?** The runner's exact-argument dispatch (S1), the existing security tests (S2) and the retired-file route (S4) cover everything; nothing new is needed.
2. **Is the arc complete?** On the security side, yes with S1 and S2 and the Internal review's finding 1.
3. **Is there a simpler set of changes, including fewer tests?** S1 adds one line to case 8(a), not a new test; S2 to S5 are plan wording.

**Briefing for the Maintainer.** The merge is safe in direction: the dispatcher checks the same files, launches the same way, and the scanner's code now runs only from bytes the audit has checked. Two things need a sentence in the plan. The new modes must refuse extra arguments, or an audit could run with URL checking off and still look normal (S1). Three security tests will break on layout, not on a bug, and the plan should say they are moved, not deleted (S2). On the upgrade question in Internal finding 2, I found no threat that a stop would answer.

**Not checked.** Any test or run, on any host. Group 3's pending `git_read.py` changes. The digests of earlier releases' runner copies. Whether any adopter CI calls `content_scan_runner.py` with arguments.

## Code review -- Claude Sonnet 5.5 (Internal) -- 2026-12-09

Verdict: **ACCEPT**, with one record fix (finding 1) that changes no code. The merged tool does what the plan says and I found no defect; the dispatcher, audit and upgrade paths each fail closed where the plan says they should. Read at `5c49bbc56` (the build `c43602c99` to `93344f3bb`, the layout-row drop `58915cdc8`, the evidence citation fix): `content_scan.py` (twin identical by `cmp`) lines 225 to 290, 960 to 1025, 1405 to 1500 and 1560 to 1659, against the old runner at `c43602c99^` (`main`, imports, `run_content_scan`); `run_security_audit.py` lines 95 to 130 and 819 to 880; the `_RETIRED_INSTALLS` rows; and every test diff in the range. I ran everything below on a separate checkout of `5c49bbc56`, not the shared tree, on the Mac, Python 3.13.

**What I ran.** The new cases: `TestOneContentScanTool` and the mixed-tree case 18 passed, the retired-runner upgrade case 2 passed, the registry planted-finding case 1 passed. `test_security_stack.py`, `test_content_scan.py` and `test_security_verification.py` together: 407 passed, 1 skipped. `test_upgrade.py -k a_07`: 3 passed (these were the three the closeout listed as failing; the layout-row drop closes them). `python tests/check_cairn.py`: 12 issues, none about the runner or this plan (the `_graph/` paths from the graph rename, three dated records, two `dev/scratch/` links).

**Falsification, by mutation on the scanner (each on a copy, then discarded).**

| Planted change | Result |
|---|---|
| Plain scan with a flag returns 0 | caught: the new plain-1 row, and the existing installed-scanner test (`test_content_scan.py` lines 180 to 212) |
| Dispatcher `FINDINGS` maps to exit 0 | caught: the new dispatcher-10 row, the new registry planted-finding case, and the existing `test_dispatcher_mode_emits_one_closed_result_document` |
| The guard that refuses `--audit` beside another argument is deleted | **nothing fails** (407 passed); see finding 2 |

**Findings.**

1. **The plan's record is behind the code.** Step 5 says "keep the runner's `layout_catalog.py` row"; `58915cdc8` dropped it on the Maintainer's word ("let's take your Option 1", quoted in that commit body). The closeout's first and second "Remaining" items still say the `scripts/` upgrade is broken, three tests fail, and `check_cairn.py` fails on the evidence file; all three are now closed (the a_07 tests pass, the strict expected failure is gone, the evidence citation was reworded in `5c49bbc56`). Satisfier: the implementer appends a short note to the closeout naming the departure from step 5 with the Maintainer's quote, and marks those two items closed. No code change. The board row 3 in `dev/PLANNING.md` still reads "ready to implement"; that is the board's own serialization point, not this review's.
2. **Informational, no change asked.** The explicit check that refuses `--audit` or `--dispatcher` beside another argument is not what stops the S1 case today: argparse does not know `--audit`, so it rejects `--audit --no-urls` with exit 2 on its own. The new test (`test_an_audit_mode_with_another_argument_scans_nothing`) therefore passes with or without that guard. It still guards the promise (the failure S1 named, someone adding `--audit` as an ordinary option) and costs five fast cases, so I keep it.
3. **Not a finding: moved code is faithful.** I compared the old `main`, `_load_verified_git_read` and the 0/1/2/3 and 0/10/20 mappings with the merged versions: the dispatcher JSON, summary text apart from "runner" to "audit", the `redirect_stdout` handling and the exit mapping are unchanged. The lazy Git reader load keeps its result in `_GIT_READ` and touches no `sys.modules` (S2); the audit's path values are computed on first use (S3); `_load_runner` now fails closed for a missing audit entry point or a lock mismatch (R4), tested with both mixes.

**Temporary order: new tests that do not guard a promise a bug would make us miss.**

- In `test_each_mode_exits_its_own_code` (`tests/test_security_stack.py`), these rows are covered elsewhere and would add nothing the other tests miss: `plain / flag / 1` (measured: the existing installed-scanner test fails on the same mutation), `plain / clean / 0` (the same existing test, by read), and `dispatcher / flag / 10` (measured: two other tests fail on the same mutation, the registry planted-finding case and the closed-result-document test). By read only, not mutated: `audit / clean / 0` and `audit / no roots / 2` look covered by `test_scan_exits_two_when_it_cannot_vouch_for_its_set` and the installed-audit cases; `dispatcher / clean / 0` and `dispatcher / no roots / 20` by the clean-install composition case and the exit-20 cases in `test_security_verification.py`. The rows that look unique, because only monkeypatched or library-level tests reached them before, are `plain / no files / 2`, `audit / flag / 1` and `audit / stale / 3` end to end through `main`; I did not mutate those.
- The other new tests each guard something a bug would hide, and I name none for cutting: `test_a_mixed_tree_makes_the_audit_degraded` (R4), the five argument cases (S1, see finding 2), `test_a_plain_scan_needs_no_git_reader_and_import_runs_no_sibling_file` (S3; no other test reads `_GIT_READ is None` at import or runs with `git_read.py` absent), `test_the_dispatcher_reports_a_planted_finding_from_the_merged_scanner` (the only test that sends a real `FINDINGS` through the registry, which refuses a repeated runner path), and the retired-runner upgrade case (both layouts, removed and kept paths).

I do not ask for the rows above to be removed: they cost seconds, and removing them is a Maintainer call under the standing rule that a cut in a protected test file needs a Security Review.

**Not checked.** Windows and Linux; the rest of the suite beyond the three files and the `-k` cases above; the digests inside the new `_RETIRED_INSTALLS` rows (the retired-runner test builds its fixtures from them through `git log`, so a wrong digest would fail it, but I did not recompute any); the full upgrade from a v0.3.0 project; a planted refusal for the `_load_runner` entry-point check beyond the two mixed-tree cases.

## Closeout dispositions -- Claude Opus 5.5 (coordinator) -- 2026-12-09

The code review (`e87c7ec8`) accepts. Each open item, disposed:

- **Step 5's kept layout row and the `scripts/` upgrade failure:** closed by `58915cdc8`. The Maintainer chose to drop the row ("In the content-scan merge, let's take your Option 1"), which departs from step 5 as written. The strict `xfail` is gone. The three `test_upgrade.py` `a_07` cases and both cases of the retired-runner test pass (5 passed, Mac, Python 3.13). **accept**.
- **The evidence file citing the deleted runner:** repointed at `5c49bbc56`. **accept**.
- **Other files naming the runner:** the board row is struck at this archive. The `run_` prefix and `repo_root.py` proposals repoint in their own builds, which follow this merge. `dev/measurement/consumer.md` records a past Consumer pass and stays as written. **accept**.
- **The generated base copy of `content-security.md`:** its lock row is `unrecoverable_base`, and no command rewrites it. Left as it was. **accept**.
- **Review finding 2 (argparse already refuses `--audit --no-urls`):** the test stays as a guard against a later change. **accept**.
- **Test rows the review measured as covered elsewhere:** rows of `test_each_mode_exits_its_own_code` in `tests/test_security_stack.py`. They are kept. They cost seconds, and cutting a test in that protected file needs its own Security Review. The Consumer's post-tag pass may cut them under its own Security Review. **wontfix**.

