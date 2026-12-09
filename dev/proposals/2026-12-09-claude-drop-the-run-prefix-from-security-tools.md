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
