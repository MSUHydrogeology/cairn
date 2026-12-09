# Plan: Move the five project-settings files to `dev/.cairn/`

**Source proposal**: dev/proposals/archive/2026-12-09-claude-tool-settings-in-dev-cairn.md
**Status**: awaiting-plan-review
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
2. **Move and repoint.** `git mv` the five files to `dev/.cairn/` and the five template sources to the matching template place. Each reader and its twin gets the path from one shared helper (a function that returns `dev/.cairn/` from the tool's own folder), not hand-written joins. Change: `install/_scaffold/config.py` install entries, `layout_catalog.py`, `_is_project_sweep_policy` in `upgrade.py` (lines 1029 and 4448 use it; a missed path would stop an adopter's edited policy being kept), `content_scan.py`, `content_scan_runner.py`, `prose_diff.py`, `run_portable_security_sweeps.py`, `run_security_audit.py` and `run_security_verification.py` (both build `_TOOL_PREFIX + name`: change the prefix list, not a string swap), `dev/release/security_check.py`, and the template twins.
3. **`prose_diff.py` history.** Its list of historical places names `scripts/`, `dev/tools/` and `dev/.cairn/`, so a tree from before the move still reads. This is for old commits only; the working tree has one place and a missing file fails as a missing file does today.
4. **Layout moves.** Edit the six existing rows: new place `dev/.cairn/<name>`, and add `dev/tools/<name>` as an old place. A 0.7 adopter goes straight to `dev/.cairn/`; a v0.9.1 or v0.10.1 adopter moves one hop. The stop when old and new both hold a file is a consistency check against a bad merge, not a security control (no attacker is assumed); the plan says so in the commit.
5. **Two policies.** `dev/release/portable_security_policy.json` is untouched. The module page says which of the two same-named files is which (adopter: empty `fingerprints`; Cairn's: 26 entries naming its own history).
6. **Doctrine surface** (descriptive and deliberation layers per `dev/DOCUMENTATION_PLAN.md`; no change to `AGENTS.md`): `dev/modules/content-security.md`, `dev/modules/portable-security-sweeps.md` and twins, `dev/agent_collaboration.md` and twin, `docs/tool-usage.md`, `install/UPGRADE.md`, `install/DEPENDENCY_BUDGET.md`, `dev/release/README.md`, `dev/release/RELEASE_PROCESS.md`. `dev/release/evidence/` is not edited.
7. **Twins and lock.** Each commit refreshes twins and `dev/.cairn/cairn-lock.yml` rows. Commit by explicit path.

**Shared with group 3** (`dev/plans/2026-12-09-shared-helpers-group-3.md`, its implementer is editing the tree now). Files both plans touch: `dev/.cairn/cairn-lock.yml` (both refresh rows), the twin copies under `templates/modules/`, and `dev/PLANNING.md` (board rows). Group 3's code files (`_session/contained.py`, `exact_replace.py`, `_intent/`, `code_map.py`, `_meter/`, `_graph/`, `interpreter.py`, `handoff.py`, `board.py`, `git_read.py`) do not overlap this plan's readers by name. Step 1 re-checks that against the final list; any code file found on both is named in the closeout and edited after its group 3 step lands. Before each edit run `intent.py list` and claim separately; take lock rows by re-reading the file at the tip, never from an old copy.

## Scope check

The same as the proposal; no change. Scope delta: preserved.

## Shown working

- Engine tests for the content scan, prose tools, sweeps and security stack, edited to the new paths.
- Layout-move tests from a 0.7, a v0.9.1 and a v0.10.1 layout, each with an edited file: the edit arrives at `dev/.cairn/`, the old path is gone, the lock is updated.
- Per reader, one test with the file present at the new path (read) beside one with it absent (fails loudly), so no reader fails loudly for the wrong reason.
- A `prose_diff.py` case reading a pre-move tree.
- A `_is_project_sweep_policy` case: an edited adopter policy at the new path is kept.
- `python tests/check_cairn.py` and `python dev/tools/link_check.py` for the prose changes. Test machinery is run by the implementer, not handed to the Maintainer.

## Plan review -- <reviewer> -- <YYYY-MM-DD>

(Not yet reviewed.)
