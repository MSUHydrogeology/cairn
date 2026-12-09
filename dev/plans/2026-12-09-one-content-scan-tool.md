# Plan: One content-scan tool (merge `content_scan_runner.py` into `content_scan.py`)

**Source proposal**: dev/proposals/archive/2026-12-09-claude-one-content-scan-tool.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/conventions.md`, `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`

Heavy tier (Decision 2026-12-09, "I accept the content_scan merge"). The settings move it waited on is archived (`587e11e23`), so the `dev/.cairn/` paths are already in both files. Group 3 of the shared helpers (`dev/plans/2026-12-09-shared-helpers-group-3.md`) is still implementing; see "Files shared with group 3".

## Build summary

Cairn ships one content-scan tool, `content_scan.py`, with the runner's audit pass as a mode, and the runner file is gone.

## What exists

Read at `beee69b6b`; nothing was run.

- `content_scan.py` (924 lines): the pattern scanner and `main`. Standard library only. `tests/check_cairn.py` imports it as a library.
- `content_scan_runner.py` (690 lines, twin identical): the audited set, the reviewed-residual baseline, the `0/1/2/3` exit, and `--dispatcher` (exit `0/10/20` plus the `cairn.security.capability-result.v1` JSON). It loads the scanner by path (`_load_content_scan`, line 490) and `git_read.py` at import (`_load_verified_git_read`, line 103).
- Callers of the runner by name (from `git grep`): `run_security_audit.py` (twin only; lines 14, 99, 120, 193, 826, 829, 857), `run_security_verification.py` (twin only; registry entry line 340), `install/_scaffold/config.py` (1781), `layout_catalog.py` (93), `dev/.cairn/cairn-lock.yml` (607), `dev/release/RELEASE_PROCESS.md` (79), `install/SAFETY.md` (189), both `content-security.md` pages and the generated `dev/.cairn/base/` copy, the roots and residuals files and their twins (comments), and tests in `tests/test_security_stack.py`, `tests/test_security_verification.py`, `tests/test_reference_scripts.py`, `tests/security/test_git_read_routes.py`.
- The upgrader already has a retired-file route: `_RETIRED_INSTALLS` in `install/_scaffold/config.py` (line 596) and `upgrade --remove-retired`, which deletes a copy only when its bytes match a listed digest. Reuse it; build no new upgrader path.

## The work

One commit per step; exact replacement; no shim; each commit refreshes twins and lock rows.

1. **Before.** Save to the scratchpad: the old pair's exit and flag count on this tree (`content_scan_runner.py`, then with `--dispatcher`: exit and JSON), and `content_scan.py` on a fixture batch. Step 3's merged tool must equal these. Name collisions between the two files' helpers are read for here (the proposal left that unmeasured).
2. **Merge the code (`content_scan.py` and its twin).** Move the runner's code in by exact replacement: the audit mode as `--audit`, and `--dispatcher` with its `0/10/20` mapping and JSON unchanged. Plain `content_scan.py <files>` is unchanged. `_load_content_scan` goes (the code is local now). `git_read.py` loads lazily, in audit and dispatcher mode only, through the same verified load as today (R2). A name clash is renamed in the moved code, never in the scanner's existing names. `content_scan_runner.py` stays until step 5, so each commit runs.
3. **Dispatcher registry (`run_security_verification.py` twin).** Only `runner_repository_path` changes, to `content_scan.py`; the digest is over the merged file; the argv, accepted exits and JSON schema do not change (R1). This is a registry change, so the Security Review reads this step first.
4. **Audit and its roster (`run_security_audit.py` twin).** `_RUNNER` and `_load_runner` point at `content_scan.py`; the `_MODULE_APPARATUS` roster (lines 118 to 120) drops the runner row; `_load_runner` still matches the lock row by `dst` and now also checks the loaded module has the audit entry point, so a merged file without it, or with a hash that does not match its lock row, is DEGRADED (R4). The missing-file fail-closed check stays.
5. **Delete and re-list.** Delete `dev/tools/content_scan_runner.py` and `templates/modules/team-gated/content_scan_runner.py`; drop the `config.py` entry (1781); add a `layout_catalog.py` removal row; add a `_RETIRED_INSTALLS` row for the runner with the digests of every version a release shipped (v0.10.1 and any earlier; the implementer takes them from `git log` on the template). Lock row (607) goes.
6. **Upgrade order (R5).** The implementer reads `_cmd_remove_retired` and the upgrade path and states, in the closeout, that an edited runner is detected before any file is replaced. If today's order replaces first, the check moves ahead of the replace in this step. Unedited: deleted. Edited: the upgrade stops, says so, and nothing is replaced. No forwarding stub.
7. **Callers and prose.** `tests/check_cairn.py` where it composes the scanner (only if it names the runner); `dev/release/RELEASE_PROCESS.md` line 79 becomes `content_scan.py --audit`; both `content-security.md` pages, the generated `dev/.cairn/base/` copy (refreshed by its usual tool), the roots and residuals files and twins (comments, hash-locked, so the lock rows are refreshed in the same commit, R6), `install/SAFETY.md`, `install/UPGRADE.md`, `CONTRIBUTING.md`, `dev/modules/security-review.md` and twin, `CHANGELOG.md`. Doctrine surface: descriptive and deliberation layers only; none in `AGENTS.md` or `docs/methodology/`.
8. **Tests, repointed.** The files named above change to the merged tool; each asserts what it did. New: (a) `0/1/2/3` one case each; (b) plain scanning works with `git_read.py` absent; (c) a mixed tree (merged file without the audit mode, or hash not matching its lock row) makes the audit DEGRADED; (d) the dispatcher through the registry against the merged file gives the same exit and JSON as step 1; (e) one upgrade test from a v0.10.1 layout, unedited runner removed and edited runner stops with nothing replaced.

## Files shared with group 3

Group 3's implementer is editing these in this tree, so this plan's commits that touch them wait for its commit and re-read at the tip: `dev/tools/git_read.py` and its twin (group 3 adds `read_hooks_path`; this plan only loads the file, so the digest the audit checks must be read after group 3 lands), `dev/.cairn/cairn-lock.yml` (both refresh rows), `install/SAFETY.md`, `CHANGELOG.md`, and `tests/security/test_git_read_routes.py` (group 3 edits near lines 720 to 790; this plan near lines 15 and 402 to 420). `install/_scaffold/config.py` is named by group 3 only as a reader. Check the intent log before each edit.

## Scope check

Same as the proposal: preserved, nothing either tool does is dropped. Additions the proposal listed only as "the plan lists them": the data files and their twins (R6), and the `_RETIRED_INSTALLS` row.

## Shown working

`tests/test_security_stack.py`, `tests/test_security_verification.py`, `tests/test_reference_scripts.py`, `tests/security/test_git_read_routes.py` and the new cases in step 8. Signals it is wrong: an exit code or flag count differs from step 1 on the same tree; an adopter's audit stops failing closed when the file is missing.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md):
cross-cutting prescription → governing layer (`AGENTS.md`);
deliberation about what to build → deliberation layer (`dev/`);
description of the software as it is → descriptive layer (`docs/`). A
plan's *Scope* must name the doctrine-surface touched (or an explicit
"no doctrine surface").
<!-- cairn:end documentation-tier-home -->

Prose gates: `python tests/check_cairn.py` and `python dev/tools/link_check.py`. Not run by this plan's author: anything; Windows and Linux are not run.

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |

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
