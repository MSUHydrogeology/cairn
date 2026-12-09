# Drop the `run_` prefix from three security tools

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: none (light has no plan)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/conventions.md`, `dev/rules/protected-surfaces.md`

## Decision summary

Rename three tools, with their `templates/modules/` twins and every live reference, and ship an upgrade step that renames the installed copies for adopters on v0.10.1, with no forwarding shim: `run_portable_security_sweeps.py` becomes `portable_security_sweeps.py`, `run_security_audit.py` becomes `security_audit.py`, and `run_security_verification.py` becomes `security_verification.py`. The dispatcher's registry of child tools is not touched, so no digest changes.

Proposed paths: `dev/tools/portable_security_sweeps.py`, `templates/modules/team-gated/portable_security_sweeps.py`, `templates/modules/team-gated/security_audit.py`, `templates/modules/default-on/security_verification.py`.

## Context

**Maintainer, 2026-12-09, verbatim:**

> "The name run_portable_security_sweeps.py seems like the first 'run' is unnecessary"

> "Yes, write the three-file rename proposal."

The three files are the only tools carrying a `run_` prefix that adds nothing: the other tools (`claim_check.py`, `content_scan.py`, `api_access_security.py`) are named for what they are. `run_portable_security_sweeps.py` exists in Cairn's own `dev/tools/` and as a twin; the other two exist only as twins under `templates/modules/`. I counted 55 live files that name one of the three (my `git grep -l`, excluding the archived proposals, archived plans and `.claude`): tests, `install/_scaffold/config.py` and `layout_catalog.py`, module pages, `docs/tool-usage.md`, `install/SAFETY.md`, `dev/rules/protected-surfaces.md`, the lock file and three allow-lists under `dev/.cairn/`. Archived records keep the old names; they describe what was true then. I ran no tests.

## Proposal

1. Rename the three files and their twins (`git mv`), and replace the name in every live reference, by exact replacement.
2. **Upgrade step.** Reuse the existing layout-move mechanism (`_LAYOUT_MOVES`, built from the `LAYOUT_INSTALLS` rows in `install/_scaffold/layout_catalog.py`), which already moves a file, keeps an adopter's edits and rewrites the lock. Change the "new" column of the three rows so a 0.7 adopter (old path `scripts/`) lands on the final name directly, and add a second hop for 0.9.1 and 0.10.1 adopters whose copy sits at `dev/tools/run_*`. The settings-move plan makes the same two-hop change for its files, so the two edits to `layout_catalog.py` are written once, in order. No stub is left at the old name.
3. **Dispatcher registry (checked; no change).** `_REGISTRY` in `templates/modules/default-on/run_security_verification.py` binds only the child runners it calls (`content_scan_runner.py` today, `api_access_security.py`, `web_hosting_security.py`) and their listed immutable files. None of the three renamed tools is a registered child or listed there; the dispatcher is the caller, and the audit's own integrity roster lists `run_security_audit.py` by name (that string is one of the replacements). So no digest, no registry entry and no capability result changes. I read the registry; I did not run the dispatcher.
4. **Order.** This lands after `dev/plans/2026-12-09-tool-settings-in-dev-cairn.md` and `dev/proposals/2026-12-09-claude-one-content-scan-tool.md`, which both edit these files and the same lock and catalog rows. Renaming first would make their file lists name paths that no longer exist. Renaming last touches each file once more.

**Cost.** One mechanical pass over about 55 files. After it, the old name must match nothing outside the archives (one `git grep` shows it).

## Rationale

The prefix says nothing the module name does not, and the name is long. Adopters are few now, and the standing direction is to restructure whole and early with no compatibility shims.

## Alternatives considered

- Do nothing: leaves the long names for good.
- Keep the old name as a stub that calls the new one: adds three files to keep, against the no-shim direction.

## Documentation / doctrine surface

Live references only: module pages (`dev/modules/portable-security-sweeps.md`, `dev/modules/security-verification.md` and twins), `docs/tool-usage.md`, `install/SAFETY.md`, `dev/rules/protected-surfaces.md`, `CHANGELOG.md` (new entry; old entries stay as written). Layer: descriptive and governing text change names only, no rule changes.

## Evidence / verification plan

Light work: no plan. After the edit, run `git grep` for the three old names outside the archives (expect none), the engine tests that name them (`tests/test_security_stack.py`, `tests/test_security_verification.py`, `tests/test_portable_security_sweeps.py`, `tests/test_upgrade.py`, `tests/test_module_merge.py`), and one upgrade test showing a 0.10.1 copy lands on the new name with its edits kept. The renamed `portable_security_sweeps.py` is a high-assurance trust root, so its content must be byte-identical apart from the name strings; a diff shows that. No scientific result is touched.

## Signals the change is wrong

A test or the dispatcher fails to find a tool by its new name; an upgraded adopter keeps a copy under the old name; the diff of a renamed file shows more than name strings.

## Scope delta

**Scope delta**: preserved

## Review -- Claude Sonnet 5.5 (Developer, Internal reviewer) -- 2026-12-09

**Tier**: light stands. A rename changes no behavior, so the proposal does not meet the heavy test in "Review rules" (it alters nothing a high-risk surface does or accepts). Two statements need correcting first; neither changes the tier.

Read at `f64213ff6`. I read the proposal, `install/_scaffold/layout_catalog.py` rows 96-103, `_LAYOUT_MOVES` in `install/_scaffold/upgrade.py`, `dev/release/security_check.py` near line 920, and the `dev/.cairn/` allow-lists. I ran no tests and no `git grep` count of my own beyond a rough one (108 files name the three tools including archives; I did not isolate the live 55). Findings only.

**[R1] A release gate names the sweep runner and is missing from the list.** `dev/release/security_check.py` line 920 sets `_SWEEP_RUNNER_PATH = "dev/tools/run_portable_security_sweeps.py"` and compares that file to a committed blob id (lines 958-970). `dev/release/gitleaks-version-support.md` also uses the old path in its commands. The proposal lists tests, config, module pages and allow-lists but not `dev/release/`. Closes it: add `dev/release/security_check.py` and `dev/release/gitleaks-version-support.md` to the replacement list, and run that gate's own test after the edit. Without this the release check looks for a file that no longer exists.

**[R2] "No digest changes" is true only of the registry.** Each renamed file names at least one of the three (the sweep runner names itself; the dispatcher and audit name each other), so its bytes change by the name strings. That changes its lock hash, the blob id `security_check.py` compares, and the path-keyed entries in `dev/.cairn/scanner-check-allow.json` (`source` rows for `run_security_audit.py`), `claim-check-allow.json` and `root-count-allow.json`. Closes it: reword item 3 to "no registry entry or child digest changes; the three files' own lock hashes and allow-list paths change by the rename", and say the lock is regenerated, not hand-edited.

**[R3] Say that `dev/.cairn/base/` keeps old names.** `dev/.cairn/base/dev/modules/portable-security-sweeps.md` is the stored merge base from an earlier release and names `scripts/run_portable_security_sweeps.py`. It should not be edited (it is what the adopter's old copy matched). The proposal's "the old name must match nothing outside the archives" check would flag it; name it as a second exception so the implementer does not "fix" it.

**[R4] Minor.** The upgrade mechanism is sound: multi-hop rows already exist for `content_scan_allowlist.txt` (rows `scripts/` then `dev/tools/` to `dev/.cairn/`), so the two-hop plan for these three files has precedent. The test in the plan should cover the 0.7 path and the 0.10.1 path, since they are different rows. Overlap: `install/_scaffold/config.py` and `layout_catalog.py` are already modified in the working tree by another writer, so the Order rule in item 4 is real; claim those files at implementation, not before.

Foundations:

1. **Should this happen as framed?** Yes. A shorter name costs one mechanical pass, and the standing direction favors doing it now.
2. **How does it fit the project?** Fits; the no-shim choice matches the restructure-early direction.
3. **Best alternative.** Do it as framed, after the two plans in item 4, with R1-R3 added to the checklist.
4. **What would show it wrong.** `security_check.py` or the dispatcher cannot find a tool by its new name, or an upgraded 0.10.1 tree keeps the old copy.

**Verdict**: ACCEPT at light, with R1-R3 folded into the replacement list and the grep check.
