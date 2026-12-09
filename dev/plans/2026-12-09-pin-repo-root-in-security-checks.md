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

## Plan review -- Claude Sonnet 5.5 (Internal) -- 2026-12-09

Verdict: **REVISE**, on two short wording fixes (1, 2); the code change itself is right and small. Read at `87721aa29` against the tree: `security_verification.py` (template) lines 296 to 360 and 530 to 575, `security_audit.py` (template) lines 88 to 235, `content_scan.py` lines 259 to 267, `tests/test_security_verification.py` lines 1735 to 1810 and 1960 to 2060, `tests/test_security_stack.py` lines 922 to 1180, `config.py` line 1339, `layout_catalog.py` lines 86 to 120, `dev/.cairn/cairn-lock.yml`, the strategy register row (line 73), `CHANGELOG.md` and the archived merge plan's review for format. I also ran one install into a scratch folder (`install/scaffold.py` with `security-verification` and `content-security` only) and read its lockfile. I ran no test and no probe of the new behavior.

**Foundations.** (1) What already exists: the `git_read.py` member, its tests and the lock rows are the precedent, and the plan follows them. (2) Is the arc complete: nearly; finding 1 is a step that does nothing as written, and finding 2 is a prose claim that outruns the audit leg. (3) Is there a simpler set: the two one-line code edits are the minimum; I would cut one test (finding 3).

**Checked and fine.** The two registry and roster lines match the plan's quoted line ranges. `repo_root.py` is loaded by path in `content_scan.py` (lines 263 to 266) and run through `runpy` at the audit's import (lines 92 to 95), and nothing hashes it today (grep of both files). `dev/tools/repo_root.py` and `templates/skills/_lib/repo_root.py` are byte-identical (`cmp`). The scratch install of only those two modules recorded `dev/tools/repo_root.py` in its lockfile and put the file in `dev/tools/` (lock line 519 of that install), so a module-only adopter has the record and a fresh install will not be DEGRADED; the upgrade path is also safe, because the record predates this change. The new path is not already in the tuple, so the repeated-path check in `RegistryEntry` (line 299) does not trip. The tests build real installs (`_g_scaffold`, `_adopter`), so no hand-made lockfile fixture needs a new row. The plan's own limit on the audit leg is accurate: the audit runs the helper before its preflight, and the helper also returns the root the preflight then uses.

1. **Step 6 asks for lock refreshes that do not exist.** `dev/.cairn/cairn-lock.yml` has no row for `security_verification.py` or `security_audit.py` (grep of the lock returns nothing for either name), and `dev/tools/` has no installed copy of either; Cairn's own tree does not install them. `repo_root.py` itself is not edited, so its row is unchanged. Step 6 and the "signal the change is wrong" line ("a clean install reports DEGRADED because the lock row is missing") send the implementer looking for rows that are not there. Satisfier: replace step 6 with "No lock row changes: neither edited template is recorded in Cairn's lock and `repo_root.py` is untouched. Run `python install/verify_integrity.py` and report its result", and say the clean-install check is the scratch install in step 4.
2. **Step 5 "closes" the register row while the audit leg stays open.** The row's gap is "`repo_root.py` runs before any hash check". After this plan the dispatcher leg is closed, but the audit still runs `repo_root.py` before its preflight, as step 2 says itself. Calling the row closed would overstate it, and the row's own trigger ("act when ... a real swap is shown") is still the right one for the audit half. Satisfier: step 5 rewrites the row to the audit-only residual, saying the dispatcher now hashes the helper and the audit only detects drift, and keeps the trigger; it does not strike or close the row. The CHANGELOG line gets the same split (the plan already says so for the changelog).
3. **The "clean-install control" case in step 3 repeats an existing one.** `control-content` in `test_a_tampered_binding_degrades_before_the_runner_launches` (mutation `none`, `content-security`) already installs the real module set, launches the runner and asserts CLEAN and the marker. Once `repo_root.py` is in the tuple, that case is the control for it. Satisfier: drop the separate control from step 3, and say `control-content` is the clean-install check.
4. **Step 3's audit case needs a mutation that still imports.** The audit runs `repo_root.py` at import, so an edit that breaks the file never reaches the preflight and fails with a different error. Satisfier: step 3 says the audit case appends a comment line to `dev/tools/repo_root.py` (as the dispatcher cases do), then asserts exit 20 and the "does not match its lockfile hash" message naming `dev/tools/repo_root.py`. Same for the step 4 by-hand run.
5. **Step 1's "plain form" is right but unexplained.** The adjacent `git_read.py` line has a `tools/` branch because the older layout kept helpers in `tools/` (`layout_catalog.py` lines 119 and 120). The plain `_TOOL_PREFIX + "repo_root.py"` gives `scripts/repo_root.py` outside `dev/tools/`, which names no real file in any layout. That is harmless, since the dispatcher only passes a lock check from an installed `dev/tools/` tree, but a reader will ask. Satisfier: one clause in step 1: "outside `dev/tools/` the path is never reached, because the dispatcher needs the installed lockfile". If the Maintainer prefers matching `git_read.py`'s branch, that is a taste choice and costs one more line.

**Briefing for the Maintainer.** The change is safe and small: the dispatcher refuses to launch the scan if `repo_root.py` is edited or unrecorded, and the audit notices the same edit afterward. Two wording fixes are needed before the Security Review result is merged in: step 6 describes lock updates that Cairn's tree does not have, and step 5 should not call the register row closed because the audit half still runs the file first. The rest are small test and wording trims.

**Not checked.** Any test, the planted edit, `verify_integrity.py`, Windows and Linux. I did not read the Security Review (it runs in parallel).
