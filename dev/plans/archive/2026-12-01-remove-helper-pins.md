# Plan: remove the helper pins inside Cairn's tools

**Source proposal**: [dev/proposals/archive/2026-12-01-claude-remove-helper-pins.md](../proposals/archive/2026-12-01-claude-remove-helper-pins.md)
**Status**: archived
**Plan review**: required(Internal); done `22bc23ed`
**Opened**: 2026-12-01
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`, `dev/agent_collaboration.md` > "Working tree and commits"

## Build summary

Every tool loads `git_read.py` (and the two other pinned helpers) by file path with no stored digest; the Git reader reads its own source for its Windows worker.

## What exists

- `git_read.py` (twins `dev/tools/` and `templates/skills/_lib/`): the Windows worker refuses unless a caller bound the source bytes and a digest (`_capture_windows_git`, `:1294-1297`; `bind_verified_source`, `:2156`; globals `_VERIFIED_SOURCE`, `_VERIFIED_SHA256`, `:86-87`). `load_verified_module` (`:347`) has no callers outside `tests/security/test_git_read.py`.
- Pinned loaders, 95 to 108 lines each, each ending in `bind_verified_source(source, _GIT_READ_SHA256)`: `content_scan_runner.py:112`, `link_check.py:107`, `run_portable_security_sweeps.py:93` (and a second binding at `:2187-2210`), `session.py:394`, `sync_doc_snippets.py:105`, `prose_diff.py` (`_GIT_SHA256`, binding at `:174`), `_intent/conflict.py:313`, `templates/modules/default-on/measurements.py:27`, `install/_scaffold/lockfile.py` (`:168`), and the test helpers line 68 of gauge.py (removed later the same day), `tests/measurements.py:66`, `tests/gen_legacy_code_review_passes.py:140`. `dev/tools/consumer.py:30` binds with a digest it computes itself.
- Other pins: `session.py:1515` (`_SKILL_COPY_HELPER_SHA256`), `exact_replace.py:43` (`_REPORT_SHA256`, used at `:241` and `:426`). `install/_scaffold/upgrade.py:110` and `:263` import `_GIT_READ_SHA256` for a CRLF-damage message.
- `release/security_check.py` names the loaders in 12 Bandit allowlist entries (`:85` to `:173`) and `load_verified_module` in one (`:112`).
- Reuse: the loaders' path tables (which folder holds the helper for `dev/tools/` versus a template location) stay as they are; only what follows the path lookup changes.

## The work

1. **`git_read.py`, both copies.** `_capture_windows_git` reads its own file with `_checked_bytes(__file__, HELPER_MAX_BYTES)` at each worker start instead of the bound globals, computes the digest of those bytes, and keeps sending it as the request's `"pin"` so the worker's existing bootstrap check (a transport check, tests at `tests/security/test_git_read.py:1766-1795`) stays. Accepted: a file replaced after import is what the next worker runs. Remove `_VERIFIED_SOURCE`, `_VERIFIED_SHA256`, `bind_verified_source` and `load_verified_module`. Keep the twins byte-identical.
2. **Each pinned loader** (the list above, in `dev/tools/`, its template twin, `lockfile.py` and the three test helpers): keep the path table; replace the rest with `importlib.util.spec_from_file_location` + `module_from_spec` + `spec.loader.exec_module`, about ten lines. Remove `_GIT_READ_SHA256` / `_GIT_SHA256`. In `run_portable_security_sweeps.py` the POSIX shim (`:2187-2210`) embeds `_checked_bytes(_GIT_READ.__file__, ...)` and its digest instead of `__verified_source__` / `__verified_sha256__`; in `consumer.py` drop the self-digest binding. A loaded module's `__file__` becomes its real path instead of a placeholder; set `__package__` as the current loader does (`_intent/conflict.py`). `lockfile.py`'s descriptor-checked loader becomes the same plain load.
3. **`session.py`** (both): load `skill_copy_receipts.py` the same way; remove `_SKILL_COPY_HELPER_SHA256`. **`exact_replace.py`** (both): load `prose_diff.py` the same way; remove `_REPORT_SHA256`, the `__verified_source__` / `__verified_sha256__` reads (`:241`, `:426`) and the check of the report's `_GIT_SHA256` against the install lock (`_require_lock_hash`, `:216`, `:238`); checking files against the lock is `verify_integrity.py`'s job.
4. **`install/_scaffold/upgrade.py`**: the CRLF-damage message (`:110`, `:263`) detects CRLF line endings in the helper directly instead of comparing digests, and keeps its text on how to restore the file.
5. **`release/security_check.py`**: remove the 13 allowlist entries that cover the removed `exec` calls; the scan then has no exemption left for them.
6. **Tests**: in `tests/security/test_git_read.py`, `tests/security/test_prose_tools.py`, `tests/test_security_stack.py`, `tests/test_security_verification.py`, `tests/test_upgrade_layout_migration.py` (`:345`) and the other files that rewrite a pin (`git grep -l "_GIT_READ_SHA256\|_GIT_SHA256\|_REPORT_SHA256\|_SKILL_COPY_HELPER_SHA256\|bind_verified_source\|load_verified_module" -- tests`), delete tests whose only subject is a pin or the removed functions; in tests that rewrite a pin only to set up a fixture, drop that step. Also: `tests/test_check_cairn_content.py`, `tests/test_doc_drift_tools.py` (its wrong-pin cases), `tests/test_intents_tool.py`, `tests/test_verify_counts.py`, `tests/unit/test_environment_canary.py`, and `test_every_tool_pins_the_digest_of_the_helper_it_runs` (with its `SAFE_GIT_SOURCE_SHA256` check). The signed test gate is retired (`dev/plans/2026-12-01-retire-the-signed-test-gate.md`), so no manifest or AST fixture needs updating. Tests of what the helpers do stay. Add one test: a Git read through the Windows worker path works with no binding (runs on Windows; skips elsewhere like the existing worker tests).
7. **Prose**: `install/SAFETY.md` (the helper-pin passage, `:448` on), `install/UPGRADE.md` (`:417`, `:466`), `dev/rules/development-environment.md` if it promises a pin, and the changed loaders' docstrings and `Promises:` lists.
8. **Lock**: finalize the changed `dev/tools/` records with `install/scaffold.py upgrade --target . --finalize <paths>`.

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

## Implementation -- Claude (Sonnet 5.5) -- 2026-12-01

**What changed** (commits `00f2f6a2`, `62f5c007`, `4be80c08`, `89e6e2a6`, and this closeout).

- `git_read.py` (both copies): `_capture_windows_git` reads its own file with `_checked_bytes(os.path.abspath(__file__), HELPER_MAX_BYTES)` at each worker start and keeps sending the digest as `"pin"`, so the worker bootstrap's transport check and its tests stay. Removed `_VERIFIED_SOURCE`, `_VERIFIED_SHA256`, `bind_verified_source`, `load_verified_module`, the worker's `__verified_*` assignments, and the reason tokens only they used (`helper-execution-failed`, `helper-pin-mismatch`, `invalid-helper-pin`, `verified-helper-buffer-unavailable`). Accepted, as the plan says: a file replaced after import is what the next worker runs.
- Loaders: `content_scan_runner`, `link_check`, `run_portable_security_sweeps`, `sync_doc_snippets`, `session` (git reader and `skill_copy_receipts`), `_intent/conflict`, `measurements` (template), `install/_scaffold/lockfile.py`, `tests/gauge.py`, `tests/measurements.py`, `tests/gen_legacy_code_review_passes.py` keep their path tables and load with `importlib.util.spec_from_file_location` + `module_from_spec` + `exec_module`. `consumer.py` drops its self-digest binding. The portable-sweeps POSIX shim reads the reader bytes with `_checked_bytes` and keeps its own `_PIN` transport check (a digest of those bytes) but no `bind_verified_source`. `exact_replace.py` loads `prose_diff.py` and `git_read.py` the same way; its installed-lock check (`_require_lock_hash`) and `prose_diff.py`'s are gone (decision for review finding 4: the lock check goes, `verify_integrity.py` owns file-against-lock checks).
- `upgrade.py`: the CRLF message now keys on `\r\n` in the helper alone; the other message was reworded because "does not match the copy this installer is pinned to" is no longer true.
- `release/security_check.py`: all 13 `B102` allowlist entries removed; only the Pulse `B314` entry remains.
- Tests: deleted the pin-only tests and the whole first-binding family in `tests/test_security_stack.py`; trimmed fixtures and loader tests elsewhere (see commit `62f5c007`); added one Windows-only test, `test_a_git_read_through_the_windows_worker_needs_no_binding`. The existing `test_hook_index_completes_through_the_windows_route_on_any_os` also runs the worker on this Mac with no binding.
- Prose: `install/SAFETY.md` (helper paragraph and Windows worker sentence), `install/UPGRADE.md`, `dev/rules/development-environment.md`, comments in `dev/tools/archive.py`, docstrings and `Promises:` lists of the changed loaders.
- Lock: nine installed records finalized (`git_read`, `_intent/conflict`, `content_scan_runner`, `exact_replace`, `link_check`, `prose_diff`, `run_portable_security_sweeps`, `session`, `sync_doc_snippets`). `consumer.py` and `archive.py` are not in the lock.

**Checks run** (interpreter `/Users/kendal30/conda_envs/cairn/bin/python`, Python 3.13, macOS, xdist):
- `tests/security/test_git_read.py` + `test_git_read_routes.py`: 99 passed, 14 skipped.
- `tests/security/test_prose_tools.py`: 68 passed, 1 skipped.
- `tests/test_portable_security_sweeps.py`, `tests/test_skills_install.py`, plus the two Git reader files and the prose tools file above (one run): 339 passed, 17 skipped. An earlier run of the sweeps file failed only on the lock record test until the lock was finalized.
- Final run after every edit: `tests/test_security_stack.py`, `tests/test_security_verification.py`, `tests/security/test_git_read.py`: 284 passed, 14 skipped.
- `tests/test_doc_drift_tools.py` + `tests/test_check_cairn_content.py`: 60 passed, 1 skipped after the edits. `tests/test_intents_tool.py`: 219 passed, 1 skipped. `tests/test_verify_counts.py` + `tests/test_replacement_tools.py`: 34 and 65 passed. `tests/test_upgrade_layout_migration.py`: 21 passed; `tests/unit/test_environment_canary.py` passed in the same run as `test_security_verification.py`.
- `bandit -t B102` over the changed non-test files: no finding. (The release `security_check.py --bandit <sha>` command was not run.)
- `claim_check.py` on every changed file: rc 0 each. Twins byte-identical (`cmp`). `git grep` for the four constant names and the two removed functions finds nothing outside dated records.

**Not checked.** Windows: no Windows host here, so the real worker run (the new test and the native worker tests) has not run; the coordinator runs it on `cairn-windows`. No graph run, no `test_graph.py coverage`, no `release/security_check.py --bandit`.

**Differences from the plan.**
- The plan's AST fixtures, gate manifest and re-pin tool no longer exist (signed gate retired); no step for them.
- Loaders no longer refuse a linked leaf, a linked parent, an oversized helper or a changed helper: a plain path load does not check these. Tests for those refusals were deleted with the pins; "missing helper refused" and "cache poisoning ignored" stay. `tests/test_security_stack.py::test_real_audit_binds_helper_before_injection` keeps the orchestrator's lock checks (missing record, duplicate record, missing leaf, tampered leaf, linked leaf) and loses the "linked parent" case, which only the loader refused.
- In `upgrade.py` an edited CRLF copy is now called CRLF damage; the "edited" message only appears when the helper is not CRLF. Its test now has one case.
- `test_security_stack.py`'s first-binding family (fixtures, member-command test, `TestNativeFirstImporterBirthChangeTime`) was removed without a replacement; no loader-by-loader "refuses a wrong layout" test remains there.
- `tests/test_verify_counts.py::test_installed_measurement_security_and_history` lost its last check (an altered installed helper is refused); that refusal was the pin.
- The plan names 13 allowlist entries; the file had 21 exec entries plus Pulse. All `B102` entries went.

## Code review -- Claude (Sonnet 5.5, fresh reviewer) -- 2026-12-01

Findings only. Evidence is the diff `71018a0d..ec90671e` (VM tool files left out) and the code at `ec90671e`. Windows not run here.

**Answer to "what could now pass that would have failed before, and is that intended?"**

| Change | Now passes that failed before | Matches accepted proposal? |
|---|---|---|
| Linked, oversized or changed helper no longer refused (all loaders) | A symlinked or replaced `git_read.py` / `skill_copy_receipts.py` / `prose_diff.py` runs | Yes. Proposal reply 3: "The symlink and size checks are dropped on purpose." |
| First-binding test family deleted (`test_security_stack.py`) | Nothing new reaches the code; the tests only proved the pins | Yes (pin tests removed), with finding 1 below |
| `test_verify_counts.py` loses its altered-helper check | An altered installed measurement helper runs | Yes, same reason |
| Lock check in `exact_replace.py` / `prose_diff.py` removed | An installed `prose_diff.py` or `git_read.py` that disagrees with the lock now runs | Not in the proposal. It came from the plan (finding 4 of the plan review), and `install/verify_integrity.py` still reports it. Say so in the release note; no code fix. |
| CRLF-edited copy reported as CRLF damage (`upgrade.py`, the `b"\r\n" in raw` test) | A helper that is both CRLF and edited gets the CRLF text, not the "edited" text | Plan item 4 allows it. The text still tells the user to restore the file. Fine. |
| 21 `B102` allowlist entries removed (plan and proposal said 12 and 13) | Nothing. The 21 are every exec entry; Bandit over `dev install release templates tests -t B102` finds none (one Medium finding remains, not B102) | Yes. Fix the count in the plan; the proposal's 12 was low. |
| Windows worker reads `git_read.py` at each worker start | A file replaced after import is what the next worker runs | Yes, named as accepted in item 1. |

Other things I checked and found sound:
- Every loader keeps its path table and loads once per call. I read the diffs of `link_check`, `exact_replace`, `prose_diff`, `session` (both loaders), `_intent/conflict`, `lockfile`, `consumer`, `run_portable_security_sweeps` and the shim; none was missed. `git grep` finds none of the eight removed names outside dated records.
- `git_read.py:1264` reads `os.path.abspath(__file__)` with `_checked_bytes`. Only the parent calls `_capture_windows_git`; the worker's placeholder `__file__` (`:1159`) is never read. Path load, template path load and temp-folder loads all get a real `__file__`. The `"pin"` transport check is intact (`:1153` compare; `:1270` sent; `:1466` key list) and its wrong-digest tests stay. The shim (`run_portable_security_sweeps.py:2111-2117`) is POSIX only and never calls `_capture_windows_git`.
- `git_read.py` twins and the seven team-gated twins, plus `session.py`, are byte-identical (`cmp`). Lock hashes for all 36 `dev/tools` records match the files on disk (read from `dev/.cairn/cairn-lock.yml`).

**Findings**

1. **A guard lost its test: the source-tree runner ignores a helper planted in the audited target.** Old `tests/test_security_stack.py::test_source_runner_ignores_target_helper_and_installed_import_rejects_it` (at `71018a0d:1069`) planted a marker-writing `dev/tools/git_read.py` in the target and showed `csr.audit(root)` did not run it. That is a path-selection guard, not a pin, and it is now untested, so a loader change that read the helper from the target would pass the suite. Fix: restore only the first half in `tests/test_security_stack.py` (plant the marker helper, call `csr.audit(root)`, assert the marker file does not exist), drop the installed-import half. About 12 lines.
2. **Same gap for the other loaders' path choice, smaller.** The deleted "wrong layout refused" cases were the only check that a loader finds the helper in the right one of dev/tools and template locations, as the plan notes ("no loader-by-loader refuses a wrong layout test remains"). `tests/test_security_stack.py`'s real-audit test and the loaders' own use in the suite cover the positive path for source and installed layouts, so I count this as a residual, not a defect. Fix: none required; name it in the closing record as untested.
3. **Compiled-code cache now runs.** The old loaders ran the bytes they read and ignored `__pycache__`. `spec_from_file_location(...).exec_module` uses a cached `.pyc` when its source stamp matches, so the parent can run code that differs from the `.py` the Windows worker is sent (`git_read.py:1264`). Same-user only, in the class the proposal accepts; no fix, but add it to the release note's list of what was loosened.
4. **Stale words.** `tests/test_verify_counts.py:23` still says "runs only from its pinned copy; a tampered, cached or misplaced copy is refused", which is no longer true. line 1326 of the gauge test (removed later the same day) (`test_real_cli_executes_its_pinned_helper`) and `tests/test_skills_self_heal.py:76` ("the pinned helper") still say pinned. Fix: edit each by exact replacement ("its helper copy; a missing copy is refused", "executes its helper", "the helper").
5. **Plan record counts.** The plan's item 5 says 13 entries and its "What exists" says 12; the file had 21. The Implementation section already says so. Fix: none beyond a one-line correction in the plan's item 5 if the Maintainer wants the record consistent.

**New-check rule.** The only check that changed what it accepts is the Windows worker's source check. Its accepted-input path is the real worker run on Windows (not run here). The transport check still refuses a planted wrong digest: `tests/security/test_git_read.py` bootstrap tests near `:1766-1795` feed a wrong digest and assert the worker refuses; that suite part was in my test selection (see below).

**Uncertain, not checked:** Windows worker end to end (the new test is Windows-only); the two release gates (`release/security_check.py --bandit <sha>`, graph); behavior when a repository sits under a Windows junction, where `_checked_bytes` now refuses the helper read for the worker (before, the loader refused earlier, so the outcome is the same but the reason text differs).

**Tests I ran** (`/Users/kendal30/conda_envs/cairn/bin/python -m pytest`, one run, five files): `tests/security/test_git_read.py`, `tests/security/test_prose_tools.py`, `tests/test_verify_counts.py`, `tests/test_upgrade_layout_migration.py`, `tests/test_skills_self_heal.py`: 206 passed, 16 skipped. Also Bandit `-t B102` over the repo (no B102 finding) and a hash comparison of the 36 `dev/tools` lock records. Not run: the other test files, the graph, Windows.

## Closeout -- Claude (Developer) -- 2026-12-01

**Done.** No tool carries a stored digest of a helper: every loader keeps its path table and loads by file path, and `git_read.py` reads its own source for its Windows worker (`00f2f6a2`, tests `62f5c007`, lock `89e6e2a6`); all 21 `B102` allowlist entries are gone. Folded from the code review: the path-selection test restored (`a81e4f3e`; that commit also carries, under its message, six test deletions from the test cut that were staged at the same time), stale "pinned" wording fixed (`409377cf`).

**Loosened, on purpose (for the release note).** A helper reached through a link, oversized, or changed after install is no longer refused by the loader (the install lock and `verify_integrity.py` still report a changed file); `exact_replace.py` and `prose_diff.py` no longer check the install lock; an edited copy with CRLF line endings is reported as CRLF damage; a cached `.pyc` can run while the Windows worker gets the `.py` bytes; the per-loader wrong-layout tests are gone.

**Checked.** Mac: the Git reader, prose tools, sweeps, skills, security stack and verify-counts files (284 passed, 14 skipped; 339 passed, 17 skipped; 100 passed); Windows: the Git reader, routes, prose tools and sweeps (321 passed, 22 skipped), and the worker and native-route tests alone (15 passed, 3 POSIX-only skips). **Not run, by the Maintainer's word:** the closing graph run; it moves to ship time.

## Plan costs

Saved Meter report age 0 min. Overall coverage is unknown. Recent attribution recovery was partial. 7704 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time |
|---|---|---|---:|---:|---:|
| implement | claude-sonnet-5-5 | medium | 133 | 3510384 | unknown |

Commits: 14 before the archive commit (changed the plan or name it).
