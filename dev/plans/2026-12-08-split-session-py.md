# Plan: Split session.py into a launcher and a package of components

**Source proposal**: dev/proposals/archive/2026-12-07-claude-split-session-py.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/testing.md`

Proposed paths:
- `templates/skills/_lib/_session/`
- `dev/tools/_session/`

## Build summary

Cairn's session helper becomes a short launcher plus a folder of ten single-purpose component files, with no change in what any command does, and the installer stops keeping its own copies of code the helper already has.

## What exists

Measured 2026-12-08 with `grep` on top-level `def`, `class` and constant lines; nothing run.

- **The file is smaller than the proposal's table.** `templates/skills/_lib/session.py` is now 2,446 lines (the one-prune-path plan removed about 50), and `dev/tools/session.py` is byte-identical (`cmp`). The proposal's line ranges are stale, so this plan cuts by function name; step 1 prints the new ranges.
- **Parts and where they sit now.** Terminal encoder (`encode_display`, `_display_unsafe_code_point`, the escape tables), then warnings and `LifecycleError`, the git wrappers and identity (`_git`, `_resolve_agent`, `_resolve_session`, `_state_dir`), then containment (`_assert_within` through `_has_symlink_component`, including `_write_replacing` and `_read_regular_bytes`), then interpreter binding (`_binding_untrusted`, `_resolve_interpreter`, `_git_binding_path`, `_read_git_pointer`), working-tree status, skill-copy refresh (`_load_vendor_targets`, `_assert_fanout_contained`, `_load_skill_copy_receipts`, `_heal_skills_fanout`), `cmd_session_start`, the handoff lock (`HandoffLock`), the handoff steps, `cmd_session_end`, and `build_parser` and `main`.
- **`_assert_fanout_contained` is a containment helper sitting in the skill-copy range.** It goes to `contained.py` with the other trust parts, not to `skill_copies.py`; the proposal's range put it in the skill-copy row.
- **The model to copy.** `dev/tools/intent.py` is a launcher over `_intent/`: it loads the package by path from its own folder, refuses a link or out-of-folder package, registers it once under one name, and re-exports its namespace with `globals().update`. The installer maps each of its seven files by row (`InstallSpec` rows in `config.py`, `layout_catalog.py` rows).
- **Who loads `session.py`.** `board.py` by path (`_session_kernel`, no `sys.modules` entry, for `encode_display` and the status vocabulary); 27 test files name it (`grep`, not `ast`); the installer and upgrader only name it in messages. `session.py` loads `git_read.py` beside itself (`_load_git_read_helper`) and `skill_copy_receipts.py` from the project's `dev/tools/` (`_load_skill_copy_receipts`).
- **Install surface.** `_SKILLS_MAPPINGS` (`install/_scaffold/config.py`) and the `skills` rows of `layout_catalog.py` list `session.py` and `skill_copy_receipts.py` as single files. `install/_scaffold/install.py` imports `SkillCopyError, reconcile_skill_copies` from `install/_scaffold/skill_copy_receipts.py`, the byte-identical extra copy. `lockfile.py` (`_git_read_helper`) shows the load-from-templates pattern with a cached module; `upgrade.py` (`_git_read_binding_refusal`) refuses a `git_read.py` with Windows line endings, and the package needs the same check or a stated reason it does not.
- **The look-alikes differ on purpose.** The installer's `_assert_fanout_contained` (`security.py`) raises `ScaffoldSecurityError`; the session's raises `LifecycleError` with a different message. `_read_regular_bytes` has about 30 installer call sites using `single_link` and `limit`. `_read_git_pointer` (`install.py`) reads an untrusted target's `.git` file; the session's reads the tool's own tree.
- **A recorded decision this plan reverses.** `dev/measurement/architecture_review.md` row 2 ("Keep their named homes; similarity alone does not justify a shared import") and its guard test `tests/security/test_code_map.py::test_public_map_keeps_critical_helpers_in_their_declared_homes` name the session homes. The Decision (accepted 2026-12-07) overrides the row; both are updated in the step that merges each pair.
- **Correction to the proposal.** `tests/security_manifest.py` holds no session entries (`grep -c session` returns 0). The pins found are `pyproject.toml` test-name patterns (`test_session_*`, `test_session_binding_*`), `dev/release/consumer.md` rows, `install/SAFETY.md`, `install/UPGRADE.md`, and the guard test above. Step 1 re-checks this with `ast`.
- **Another implementer is editing `config.py` and `layout_catalog.py`.** Steps 2, 5 and 8 touch those files by function and row name; claim them and read `git log` first.

## The work

Every step is its own commit. Every step copies the template folder to `dev/tools/` in the same commit and runs `cmp -r`. A moved function body is cut and pasted: the commit shows each body byte-identical to its old text. The only deliberate edits are named below.

1. **Measure, no code.** With `ast`, list the tests that read private names of `session.py` and a call graph of the groups; print the new line ranges; record `session-start`, `session-end` and `session-end --dry-run` output on one synthetic repository at the current commit, kept outside the repo, as the "before" for step 10. A seam is added only where a test stops reaching moved code, and only as its own named step.
2. **Launcher, package and install rows.** Create `templates/skills/_lib/_session/` (installed as `dev/tools/_session/`) and move everything except `build_parser` and `main` into its `core.py` unchanged, and make `session.py` the launcher: load `_session/` by path from its own folder, refuse a link or an out-of-folder package or a missing one (plain message, non-zero exit), register the package once under a private name derived from the launcher's resolved path, and re-export every name `board.py` and the tests read. This temporary `core.py` is why the safe parts can move before the trust parts: a moved component reaches what has not moved yet through `core`, and the file is deleted when it is empty. Add the package files to `_SKILLS_MAPPINGS`, `layout_catalog.py`, the lockfile and the upgrader's binding check (CRLF refusal as for `git_read.py`, or a stated reason none is needed). Widen the byte-copy sentence in `protected-surfaces.md` to `_session/`. Tests: two loads of the launcher share one package and one `HandoffLock` state; a different path does not clash; a linked, outside or missing `_session/` refuses; `board.py`'s load still works.
3. **Shared helpers** into `_session/shared.py`, public names. The `_load_git_read_helper` path (beside `__file__`) becomes the launcher folder's parent, the one deliberate edit, with a refusal test.
4. **Safe components, one commit each:** `git_state.py`, `start.py`, `lock.py`, `handoff.py` (the prune code as one-prune-path left it), `end.py`. Public names in the step that moves each.
5. **One skill-copy component.** `skill_copies.py` holds `_load_vendor_targets`, `_vendor_path_parts`, `_heal_skills_fanout` and all of `skill_copy_receipts.py`, each body cut and pasted, the commit listing which old file each came from. The deliberate edits: `_load_skill_copy_receipts` and its "unavailable" refusal become an import of the component (refusal test). The installer loads the package once, cached like `_GIT_READ_MODULE`, and takes `reconcile_skill_copies` and the one `SkillCopyError` class from it; it keeps passing its own safety functions. A bare-file load that cannot reach `shared` is not used. Then delete `install/_scaffold/skill_copy_receipts.py` after running the installer's load without it, delete `templates/skills/_lib/skill_copy_receipts.py` and `dev/tools/skill_copy_receipts.py`, add a `_RETIRED_INSTALLS` row for `dev/tools/skill_copy_receipts.py` (digests per released version, as the retire-verify-stems plan does) with an upgrade test, and repoint the seven guard files: `tests/test_engine_copy_fallback_contained.py`, `test_python_floor.py`, `test_scaffold_substrate.py`, `test_security_leaf.py`, `test_skills_fanout.py`, `test_skills_install.py`, `test_skills_upgrade.py`. The last two call the path a protected refusal path, so that edit gets read line by line. If a real reason for the copy appears, keep it and say why. The installer then runs only from a source tree with `templates/` beside it.
6. **Trust part: interpreter.** `interpreter.py` holds `_resolve_interpreter`, `_binding_untrusted`, `_git_binding_path`, `_read_git_pointer` and their constants. Cut and paste only; no change to schema, validation order, fallback, warnings or subprocess use. The commit carries the byte-identical diff. The promise paragraph moves into the new docstring and the launcher points to it.
7. **Trust part: contained file work.** `contained.py` holds `_assert_within` through `_has_symlink_component` and `_assert_fanout_contained`. Same method.
8. **Trust part: terminal encoder.** `encoder.py` holds `encode_display` and its tables; the "no second escape table" sentence moves with it. Delete `core.py` here and confirm it is empty.
9. **Installer look-alikes, one reviewed step each** (`_read_regular_bytes`, `_assert_fanout_contained`, `_read_git_pointer`). First compare the pair line by line in the commit body. Where the installer's version differs on purpose (exception class, `single_link`, `limit`, an untrusted target), the shared piece must cover that case with a test that fails if the installer's old refusal is lost, before the installer's copy is deleted. A pair that cannot merge without weakening either side is dropped with the reason. Update the architecture-review row and the guard test.
10. **Closeout checks, once:** (a) before and after output identical on the step 1 repository; (b) break one function in each component temporarily and see a test fail, then undo it; (c) the hostile-state tests (`test_session_writes_contained`, `test_session_binding_*`, `test_session_failsafe`, `test_security_leaf`, the installer refusal tests) pass unchanged, each with a hand-written expected refusal; (d) the installer refusal tests pass with the extra copy gone; (e) prose gates on edited Markdown. The 27 test files over ten need host, file count and time shown to the Maintainer first; run them through the graph runner with `/Users/kendal30/conda_envs/cairn/bin/python`, in batches.

Doctrine surface: `dev/rules/protected-surfaces.md` (byte-copy sentence only), `dev/measurement/architecture_review.md` (two rows plus the guard-test sentence), `dev/modules/` pages naming `session.py`, `install/SAFETY.md`, `install/UPGRADE.md`, `CHANGELOG.md` (one Unreleased line, upgrade note for the retired file), `dev/PLANNING.md` row. No `AGENTS.md` change. High-risk surfaces touched: the installer (`install.py`, `security.py`, `lockfile.py`, `upgrade.py`, `config.py`, `layout_catalog.py`) and the session trust root.

## Scope check

The same as the accepted proposal and its Decision (heavy tier, whole split). Differences, none dropping scope: the cut is by function name because the file shrank; the temporary `core.py` carries the safe-first order; `_assert_fanout_contained` goes to `contained.py`; the proposal's `security_manifest.py` claim is corrected above. One question for the Maintainer, not blocking: the proposal says each trust step is "Security-Reviewed", but the review rules give a heavy plan one Security Review at the plan stage and none at code review; a further one is the Maintainer's to authorize. This plan makes each trust step a separate commit with a byte-identical diff and asks for no more unless the Maintainer calls for it.

## Shown working

- `session-start`, `session-end` and `--dry-run` output identical before and after on the same synthetic repository.
- Two loads of the launcher share one package; linked, outside and missing `_session/` refuse.
- A broken function in each component fails a test.
- Hostile-state and installer refusal tests pass unchanged with the extra copy and the three look-alikes gone, or the dropped pair is recorded with its reason.
- Upgrade removes an unedited old `dev/tools/skill_copy_receipts.py`; `cmp -r` of template and `dev/tools/` copies is clean.
- Prose gates on the Markdown changed: `python dev/tools/claim_check.py`, `python dev/tools/link_check.py`, `python tests/check_cairn.py`.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
