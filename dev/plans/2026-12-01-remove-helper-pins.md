# Plan: remove the helper pins inside Cairn's tools

**Source proposal**: [dev/proposals/archive/2026-12-01-claude-remove-helper-pins.md](../proposals/archive/2026-12-01-claude-remove-helper-pins.md)
**Status**: awaiting-plan-review
**Plan review**: required(Internal)
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`, `dev/agent_collaboration.md` > "Working tree and commits"

## Build summary

Every tool loads `git_read.py` (and the two other pinned helpers) by file path with no stored digest; the Git reader reads its own source for its Windows worker.

## What exists

- `git_read.py` (twins `dev/tools/` and `templates/skills/_lib/`): the Windows worker refuses unless a caller bound the source bytes and a digest (`_capture_windows_git`, `:1294-1297`; `bind_verified_source`, `:2156`; globals `_VERIFIED_SOURCE`, `_VERIFIED_SHA256`, `:86-87`). `load_verified_module` (`:347`) has no callers outside `tests/security/test_git_read.py`.
- Pinned loaders, 95 to 108 lines each, each ending in `bind_verified_source(source, _GIT_READ_SHA256)`: `content_scan_runner.py:112`, `link_check.py:107`, `run_portable_security_sweeps.py:93` (and a second binding at `:2187-2210`), `session.py:394`, `sync_doc_snippets.py:105`, `prose_diff.py` (`_GIT_SHA256`, binding at `:174`), `_intent/conflict.py:313`, `templates/modules/default-on/measurements.py:27`, `install/_scaffold/lockfile.py` (`:168`), and the test helpers `tests/gauge.py:68`, `tests/measurements.py:66`, `tests/gen_legacy_code_review_passes.py:140`. `dev/tools/consumer.py:30` binds with a digest it computes itself.
- Other pins: `session.py:1515` (`_SKILL_COPY_HELPER_SHA256`), `exact_replace.py:43` (`_REPORT_SHA256`, used at `:241` and `:426`). `install/_scaffold/upgrade.py:110` and `:263` import `_GIT_READ_SHA256` for a CRLF-damage message.
- `release/security_check.py` names the loaders in 12 Bandit allowlist entries (`:85` to `:173`) and `load_verified_module` in one (`:112`).
- Reuse: the loaders' path tables (which folder holds the helper for `dev/tools/` versus a template location) stay as they are; only what follows the path lookup changes.

## The work

1. **`git_read.py`, both copies.** `_capture_windows_git` reads `Path(__file__).read_bytes()` once per worker start (bounded by `HELPER_MAX_BYTES`) instead of the bound globals. Remove `_VERIFIED_SOURCE`, `_VERIFIED_SHA256`, `bind_verified_source` and `load_verified_module`. Keep the twins byte-identical.
2. **Each pinned loader** (the list above, in `dev/tools/`, its template twin, `lockfile.py` and the three test helpers): keep the path table; replace the rest with `importlib.util.spec_from_file_location` + `module_from_spec` + `spec.loader.exec_module`, about ten lines. Remove `_GIT_READ_SHA256` / `_GIT_SHA256`. In `run_portable_security_sweeps.py` drop the second binding (`:2187-2210`); in `consumer.py` drop the self-digest binding.
3. **`session.py`** (both): load `skill_copy_receipts.py` the same way; remove `_SKILL_COPY_HELPER_SHA256`. **`exact_replace.py`** (both): load `prose_diff.py` the same way; remove `_REPORT_SHA256` and the `__verified_source__` / `__verified_sha256__` reads (`:241`, `:426`).
4. **`install/_scaffold/upgrade.py`**: the CRLF-damage message stops naming a digest (`:110`, `:263`); it still says a tool file was damaged and how to restore it.
5. **`release/security_check.py`**: remove the 13 allowlist entries that cover the removed `exec` calls; the scan then has no exemption left for them.
6. **Tests**: in `tests/security/test_git_read.py`, `tests/security/test_prose_tools.py`, `tests/test_security_stack.py`, `tests/test_security_verification.py`, `tests/test_upgrade_layout_migration.py` (`:345`) and the other files that rewrite a pin (`git grep -l "_GIT_READ_SHA256\|_GIT_SHA256\|_REPORT_SHA256\|_SKILL_COPY_HELPER_SHA256\|bind_verified_source\|load_verified_module" -- tests`), delete tests whose only subject is a pin or the removed functions; in tests that rewrite a pin only to set up a fixture, drop that step. Tests of what the helpers do stay. Add one test: a Git read through the Windows worker path works with no binding (runs on Windows; skips elsewhere like the existing worker tests).
7. **Prose**: `install/SAFETY.md` (the helper-pin passage, `:448` on), `install/UPGRADE.md` (`:417`, `:466`), `dev/rules/development-environment.md` if it promises a pin, and the changed loaders' docstrings and `Promises:` lists.
8. **Lock and signing**: finalize the changed `dev/tools/` records with `install/scaffold.py upgrade --target . --finalize <paths>`. `lockfile.py`'s constant leaves the engine, so an AST pin is owed; the templates are frozen, so this lands in one ordinary ceremony after the frozen-files transition (`dev/plans/2026-12-01-freeze-only-installer-templates-security.md`).

No doctrine surface under `docs/methodology/`.

## Scope check

The same as the accepted proposal with the Maintainer's tidier version ("Yes, I accept it, with the tidier version"): the Git reader reads its own source, so callers hand it nothing.

## Shown working

- `tests/security/test_git_read.py`, `tests/security/test_git_read_routes.py`, `tests/security/test_prose_tools.py`, `tests/test_portable_security_sweeps.py`, `tests/test_skills_install.py` on the Mac, and the Windows worker test on `cairn-windows`.
- `release/security_check.py` (Bandit) reports no `exec` of a buffer and no unused allowlist entry.
- After the change, `git grep` for the four constant names and the two removed functions finds nothing outside archived records.
- The graph run its edits select, on each host, with the Maintainer's approval for any run over ten files.

## Plan review -- <reviewer> -- <YYYY-MM-DD>
