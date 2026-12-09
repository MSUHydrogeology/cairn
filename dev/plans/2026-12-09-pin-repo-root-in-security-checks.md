# Plan: Pin `repo_root.py` in the security checks

**Source proposal**: dev/proposals/archive/2026-12-09-claude-pin-repo-root-in-security-checks.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`, `dev/rules/conventions.md`

Heavy tier (Decision 2026-12-09, "Yes", to "Do you accept it as written, at heavy tier?"). The content-scan merge (`6fee921f7`) and the `run_` prefix rename (`b0e46fdff`) are both in, so the two files this plan edits are now `templates/modules/default-on/security_verification.py` and `templates/modules/team-gated/security_audit.py`. Read at `7ad7c06fa`; nothing was run.

## Build summary

The security dispatcher now refuses to launch the content scan if `repo_root.py` is missing, unrecorded or edited, and the Python audit reports DEGRADED for the same file.

## What exists

- The dispatcher's `content-security` registry entry (`security_verification.py`, `_REGISTRY`, lines 337 to 359) lists `additional_immutable_paths`: three settings files and `git_read.py`. `_bind_runner` hashes every listed path against the lockfile before the child starts. The runner is `content_scan.py`; it loads `repo_root.py` by path at start (`content_scan.py` lines 263 to 266), and nothing hashes that file.
- The audit's `_MODULE_APPARATUS` (`security_audit.py` lines 117 to 128) lists the same members for `content-security`, and `integrity_preflight` requires each to be recorded, present and hash-matched. The audit itself runs `repo_root.py` through `runpy` at import (lines 92 to 95), before the preflight can read a hash.
- `dev/tools/repo_root.py` already has a lock row (`dev/.cairn/cairn-lock.yml`, `verbatim: true`, source `skills/_lib/repo_root.py`) and is installed with the other skills, so no lock row is added. `dev/tools/repo_root.py` and the template copy are byte-identical (proposal review, `cmp`). The `templates/skills/_lib/repo_root.py` path is a source-tree fallback only; `tests/_repo_root.py` is a Cairn-only helper.
- Test shapes to extend: `tests/test_security_verification.py` has `test_a_tampered_binding_degrades_before_the_runner_launches` (parametrized from about line 1971; the `content-security` members use `dev/tools/git_read.py` and the settings files) and the `git_read.py` drop cases near line 1743. `tests/test_security_stack.py` exercises the audit's preflight.

## The work

Doctrine surface: descriptive and deliberation layers only (the register row, `CHANGELOG.md`, the module page if it names the list). Nothing in `AGENTS.md` or `docs/methodology/`. Exact replacements, re-read at the tip; the registry is a high-risk surface, so each edit is one line.

1. **Dispatcher.** In `security_verification.py`, add `(_TOOL_PREFIX + "repo_root.py"),` to the `content-security` entry's `additional_immutable_paths`. Use the plain form, not the `git_read.py` line's `tools/` branch. No other registry field changes.
2. **Audit.** In `security_audit.py`, add `(_TOOL_PREFIX + "repo_root.py"),` to the `content-security` row of `_MODULE_APPARATUS`, beside `_GIT_READ_REL`. This leg is drift detection only: the audit loads `repo_root.py` before its preflight runs, as it loads its own file, so a deliberate swap runs first. The register row and CHANGELOG line say so, and do not call the audit leg a closed gap.
3. **Tests.** Add one `repo_root.py` member to the parametrized cases in `tests/test_security_verification.py` (edited, record dropped, and one linked-leaf, using the existing mutations), and a clean-install control showing a fresh install is not DEGRADED. Add one case in `tests/test_security_stack.py` where the audit's preflight reports DEGRADED for an edited `dev/tools/repo_root.py`. No new framework.
4. **Planted edit, run by hand.** In a scratch install copy, change one byte of `dev/tools/repo_root.py`. Run the dispatcher (expect DEGRADED, exit 20, detail naming the path) and the audit (expect DEGRADED from the preflight). Record the commands and results in the closeout.
5. **Prose.** Close the register row in `dev/strategy/2026-08-05-codex-security-strategy.md` (line 73), stating the split: dispatcher leg real protection, audit leg drift-only. Add one `CHANGELOG.md` line under Unreleased. If `dev/modules/content-security.md` or `dev/modules/security-verification.md` lists the roster, add the file there. Update the board row in `dev/PLANNING.md`.
6. **Lock rows.** Refresh the two edited templates' rows and their installed copies with `upgrade --finalize <path>` after each edit.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md):
cross-cutting prescription → governing layer (`AGENTS.md`);
deliberation about what to build → deliberation layer (`dev/`);
description of the software as it is → descriptive layer (`docs/`). A
plan's *Scope* must name the doctrine-surface touched (or an explicit
"no doctrine surface").
<!-- cairn:end documentation-tier-home -->

## Scope check

Same as the proposal (scope delta: none). One reading for the reviewer: the proposal's step 3 said no lock row is added; this plan keeps that and adds a clean-install control test instead.

## Shown working

`tests/test_security_verification.py` (the new `repo_root.py` members and the clean-install control), `tests/test_security_stack.py` (the audit preflight case), and the planted-edit run in step 4. Signals the change is wrong: the registry fails on import (a repeated path), or a clean install reports DEGRADED because the lock row is missing. Not run by this plan: the full certification.

<!-- cairn:slot acceptance-doc-tooling -->
  Cairn's doc surface is mostly hand-authored Markdown read on GitHub;
  the doc tooling is drift-prevention, not generation:
  - **Prose-integrity gate** — `python tests/check_cairn.py` for any Markdown change.
  - **Link check** — `python dev/tools/link_check.py` for the broader sweep.
  <!-- cairn:end acceptance-doc-tooling -->

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
