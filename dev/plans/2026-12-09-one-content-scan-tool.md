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
