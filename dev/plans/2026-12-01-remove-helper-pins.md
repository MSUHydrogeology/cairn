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

## Plan review -- Claude (Sonnet 5.5, fresh reviewer) -- 2026-12-01

Findings only. Evidence is at commit 56d8fbfc.

1. **Reading `Path(__file__)` is safe in every load path the plan keeps, but one caller reads the buffer another way.** The dev/tools and template copies, and a copy in a temporary folder (`tests/security/test_prose_tools.py:57-58`, `tests/security/test_git_read.py:42`), all get a real `__file__` from `spec_from_file_location`. The Windows worker itself never needs it: the worker only runs `_windows_worker_run` -> `_capture_windows_child` (`git_read.py:1486`, `:1577`), and its `__file__` is the string `"<verified git_read buffer>"` (`:1192`); only the parent calls `_capture_windows_git` (`:794`). Fix: say in item 1 that the worker's placeholder `__file__` is fine because only the parent reads the file. The one real break is `run_portable_security_sweeps.py:2187-2188`, which reads `_GIT_READ.__verified_source__` and `__verified_sha256__` to embed the Git reader in its POSIX shim (`:2194-2210`). The plan says only "drop the second binding"; the shim still needs the source bytes and a digest for its own `_PIN` check. Fix: item 2 should name this block and say the bytes now come from `git_read._checked_bytes(path, HELPER_MAX_BYTES)` (or the same read the loader used), and that the shim keeps or drops its `_PIN` check and its `bind_verified_source` call (`:2210`) on purpose. Note the shim module's `__file__` is `"<verified embedded Git reader>"` (`:2206`); that is harmless on POSIX but only because the shim never reaches `_capture_windows_git`.

2. **Read the file with the existing checked reader, and decide what the worker request still carries.** Item 1 says `Path(__file__).read_bytes()`. `_checked_bytes` (`git_read.py:358`, used by `load_verified_module`) already refuses links, size changes and oversize. Fix: use it, so the new read is no weaker than the one removed. Also, `_capture_windows_git` puts `"pin"` in the request (`:1301`), the bootstrap compares it to the source (`:1181-1186`), `_windows_worker_run` lists `"pin"` in `common_keys` (`:1498`), and `tests/security/test_git_read.py:1766-1795` feed the bootstrap a wrong digest. The plan does not say whether this transport check stays. Fix: state it. The simplest course keeps it, with the digest computed from the bytes just read; it only detects damage on the pipe. Then `:1766-1795` stay. If it goes, those tests and the bootstrap change too. One behavior change to record in the plan: the parent now reads the file at each worker start, so a file replaced after import runs in the worker while the parent runs the old code. Today both run the bound bytes. The plan should note this as accepted.

3. **Loader behavior with a plain `spec_from_file_location` load is the same, with three things to name.** Today's loaders (`link_check.py:112-141`, `consumer.py:30`, `exact_replace.py:241`) already skip `sys.modules`, and `module_from_spec` does too, so a second load of the same file still gives a separate module with its own globals, as before. `consumer.py:30` uses a normal `import git_read`, which does register one; that is unchanged. Three changes: (a) `__file__` becomes the real path instead of a placeholder (`session.py:486`, `lockfile.py:163`, `conflict.py:309`, `exact_replace.py:239`); search for readers of the placeholder before the edit. (b) `__package__` was `""` in `load_verified_module` (`:365`) and is unset for `ModuleType`; `spec_from_file_location` gives the module name as its own, which is fine for flat files, but `_intent/conflict.py` is in a package folder, so check its relative imports. (c) The module name passed in matters if `NamedTuple` classes in `git_read.py` (`:95`, `:142`) are ever pickled or looked up through `sys.modules`; I found no such use. Fix: add (a) and (b) as a one-line check in item 2.

4. **`exact_replace.py` has more pin logic than the two lines the plan names.** Beyond `:241` and `:426`, `_git_binding(digest)` (`:233-245`) takes a digest from the report's `_GIT_SHA256` (`:426`) and, for an installed copy, checks it against the install lock with `_require_lock_hash` (`:216`, `:238`, `:251`). The plan keeps `prose_diff.py` free of `_GIT_SHA256` (item 2) but never says what happens to the lock check. Fix: item 3 should say whether the installed-lock check stays (it protects against a swapped file in an adopter tree and is not a stored digest in code) or goes, and that `_git_binding`'s argument and the `getattr(report, "_GIT_SHA256", None)` read at `:426` are removed either way.

5. **Work-list gaps in tests and fixtures.** The `git grep` in item 6 finds these files that the plan does not name: `tests/test_check_cairn_content.py`, `tests/test_doc_drift_tools.py` (class `TestGitReadPhysicalBindings`, "wrong-pin" cases), `tests/test_intents_tool.py`, `tests/test_verify_counts.py`, `tests/unit/test_environment_canary.py`, `tests/fixtures/scaffold_ast_known_new.json`. Also `tests/fixtures/gate_manifest.json` lists deleted tests by node id (`:268` wrong-pin, `:1034` `test_every_tool_pins_the_digest_of_the_helper_it_runs`, `:1944-1947`), so deleting a test without editing the manifest leaves stale ids. `tests/security/test_git_read.py:1926` (`test_every_tool_pins_...`) also checks a `SAFE_GIT_SOURCE_SHA256` line and `_REPORT_SHA256`; delete it with the constants. Fix: add the gate manifest and these files to item 6, and say the manifest edit is by exact replacement.

6. **Template twins and the other listed names check out.** `git_read.py` copies are byte-identical (`cmp`), `load_verified_module` has no caller outside the test file, and the 13 allowlist entries match `release/security_check.py:85-173`. `upgrade.py:110` and `:263` import `_GIT_READ_SHA256` and use it at `:263-269` to tell CRLF damage from other damage; with no stored digest that distinction cannot be made, so item 4 should say the two message texts collapse to one (or name how CRLF is still detected). Also check `install/_scaffold/lockfile.py`'s loader, which reads through its own descriptor code (`:140-163`); after the change it reads from the engine path with no digest, so say whether its link and identity checks stay or the plain load replaces them.

Not run: any test, Bandit, or a Windows run; this review is from reading the code at the commit named above.

