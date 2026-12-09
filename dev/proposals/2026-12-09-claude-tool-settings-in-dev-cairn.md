# Move the five project-settings files from `dev/tools/` to `dev/.cairn/`

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: awaiting-review
**Proposed tier**: standard
**Plan review**: required(Internal)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/conventions.md`, `dev/rules/testing.md`

## Decision summary

Move the five settings files that sit among the tools (`content_scan_allowlist.txt`, `content_scan_residuals.txt`, `content_scan_roots.txt`, `prose_roots.txt`, `portable_security_policy.json`) from `dev/tools/` to `dev/.cairn/`, where Cairn keeps its other project settings. Update every reader, the template twins, the installer and the tests, and add an upgrade step that moves the files for v0.9.1 adopters, with no fallback to the old place. Cairn's own `dev/release/portable_security_policy.json` stays where it is.

Proposed paths: `dev/.cairn/content_scan_allowlist.txt`, `dev/.cairn/content_scan_residuals.txt`, `dev/.cairn/content_scan_roots.txt`, `dev/.cairn/prose_roots.txt`, `dev/.cairn/portable_security_policy.json`.

## Context

**Maintainer direction, 2026-12-09**, verbatim:

> "There are several .txt and .json files in dev/tools, these honestly seem like dev/.cairn things to me"

> "Yes, please write this proposal"

Standing direction: restructure now while adopters are few, with no compatibility shims.

`dev/tools/` holds code. These five files are settings a project edits (what the content scanner allows, which roots it scans, which roots the prose tools read, the sweep policy). `dev/.cairn/` already holds the project's settings (`profile.yml`, `claim-check-allow.json`, `root-count-allow.json`, `scanner-check-allow.json`). All five are in the install maps of v0.9.1 and the latest release, v0.10.1, so adopters have them under `dev/tools/` today. Measured: `git grep` finds the names in about 40 files, among them `install/_scaffold/config.py` (install entries), `layout_catalog.py`, `upgrade.py`, `content_scan.py`, `content_scan_runner.py`, `prose_diff.py`, `run_portable_security_sweeps.py`, `run_security_audit.py`, `run_security_verification.py`, `dev/release/security_check.py`, their twins under `templates/modules/`, module pages and eight test files. The list is the starting point for Step 1, not the final count.

## Proposal

1. **Step 1, list every reader.** Search the tree for each of the five names and write down each reader, twin, module page, test and doc that names one. Nothing later is sized until this list exists.
2. **Step 2, move and repoint.** `git mv` the five files to `dev/.cairn/` and the five template sources to the matching template location. Change each reader and its twin to the new path, change the install entries and layout catalog, and fix the module pages and docs that name the old path. A reader that cannot find a file at the new path fails as it does today for a missing file; there is no search of the old path.
3. **Step 3, the upgrade step.** Add one move step to `install/_scaffold/upgrade.py` that moves each of the five from `dev/tools/` to `dev/.cairn/` for an adopter on v0.9.1 or v0.10.1, and keeps the adopter's edits (the file is moved, not replaced). If both places hold a file, the step stops and names both; it does not choose. It writes the lock entry at the new path and removes the old one.
4. **Step 4, the two policies.** `dev/release/portable_security_policy.json` is Cairn's own release policy and stays. Measured difference: the adopter policy (`dev/tools/`) has an empty `fingerprints` list; Cairn's has 30 or so entries naming findings in Cairn's own history, which an adopter must not inherit. The two are different files with the same name; the module page says which is which.

Touches: the content scanner, the prose tools and the portable sweep reader, which are protected surfaces (the sweep policy is a named trust root, so the plan carries an Internal Security Review of Step 2 only for that file). Cost to keep: none beyond today; the files stay the same size. What could go wrong: a reader missed in Step 1 silently reads nothing; the tests must make each reader fail loudly when its file is absent.

## Rationale

Settings and code are separated everywhere else in Cairn; these five are the exception. Moving them once now costs one upgrade step for the few current adopters; later, with more adopters, the same move costs more.

## Alternatives considered

* **Do nothing.** No cost today, but the split stays confusing and the move only gets dearer.
* **Move and leave a fallback to the old place for one release.** Rejected by the standing direction: a shim is a second path to test and remove later.
* **Merge the two portable policies into one file.** Rejected: one is empty by design for adopters, the other holds Cairn's history.

## Documentation / doctrine surface

`dev/modules/content-security.md`, `dev/modules/portable-security-sweeps.md` and their template twins, `dev/agent_collaboration.md` and its template twin, `docs/tool-usage.md`, `install/UPGRADE.md`, `install/DEPENDENCY_BUDGET.md`, `dev/release/README.md`, `dev/release/RELEASE_PROCESS.md`. Routing is by layer per `dev/DOCUMENTATION_PLAN.md`: tool descriptions in `docs/`, deliberation in `dev/`, no change to `AGENTS.md`. Evidence files under `dev/release/evidence/` record past runs and are not edited.

## Evidence / verification plan

Measured so far: the file list above, the five files' presence in the v0.9.1 and v0.10.1 install maps, and the fingerprint difference between the two policies (from `diff` of the two JSON files). Not run: any test.

Plan checks: the engine tests for the content scan, prose tools, sweeps and security stack, edited to the new paths; an upgrade test that starts from a v0.9.1 and a v0.10.1 layout with an edited file and shows the edit arrives at the new path, the old path is gone and the lock is updated; a test that a missing file at the new path fails loudly. No new tests for prose. No scientific result is touched.

## Signals the change is wrong

An adopter's scan or sweep reads an empty setting after upgrade; the upgrade step meets both places filled in an ordinary v0.9.1 or v0.10.1 install; a reader is found after the move that still names the old path.

## Scope delta

**Scope delta**: preserved
