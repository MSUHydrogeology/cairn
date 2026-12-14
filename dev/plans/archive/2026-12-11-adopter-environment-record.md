# Plan: Let adopters create the environment record, record folders on Windows, and run the project's Python

**Source proposal**: [#120](../../proposals/archive/2026-12-11-claude-adopter-environment-record.md), [#123](../../proposals/archive/2026-12-11-claude-environment-folders.md) and [#128](../../proposals/archive/2026-12-11-claude-native-runs-see-the-project-python.md), each accepted at heavy tier on 2026-12-11, one plan with one Security Review
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (the interpreter binding, its readers and writer, and shipped Python templates are high-risk); `dev/agent_collaboration.md` > "Review rules" (an attacker for each new refusal), "Working tree and commits" (functional prose by exact replacement), "Verification" and "Cairn Plain Language" rule 12; `dev/rules/testing.md`

<!-- claim-check-allow: tests/test_session_interpreter.py:232?908?921 -->

## Build summary

An adopter creates the environment record with `session.py environment init`, the record and the test graph accept the project's own Python (a virtual environment's `bin/python`, inside the checkout if Git does not track it), folder values work on Windows, and MATLAB tests receive the project's Python as `CAIRN_PYTHON`.

Terms. *The record* is `cairn/local-env.json` in the worktree's Git administration folder; *the binding* is its `interpreter` entry, the Python sub-tools run under. A *venv* (virtual environment) has its own `bin/python`, on Mac and Linux a link that finds the venv's packages only when started by its own path.

## What exists

Read at `6cc9ea60f`; nothing run. Template and `dev/tools` copies of each Python file are identical (`cmp`).

Reused: `_binding_untrusted`'s one `git ls-files --stage` call; `set_host`'s preview-then-`--confirm` pattern; the installer's `_session_package()`, which already loads `templates/skills/_lib/_session/` by file path; the `program_keys` and `project_inputs` hooks in the graph's `build.py`.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `interpreter.check_interpreter_path(value, shown_cfg)` | New, moved out of `resolve_interpreter` for the writer to share. Promises: refuse what the refusal map below moves here; return `present` or `absent`; follow links. |
| `interpreter.is_tracked_program` | Extended. Compares resolved locations only, walking every link in the chain from the anchor (each parent and `readlink` result), folding case as `_canonical_caseless` does. True when Git tracks the file, any link on the way, or any path in the program's environment folder (nearest folder above it with `pyvenv.cfg` or `conda-meta`). |
| `interpreter._binding_untrusted` | Does that work in its one `ls-files` call. |
| `environment.write_binding(root, interpreter, *, replace=False, dry_run=False)` | New, the one writer. Promises: run `check_interpreter_path` and the tracked check, then #120 Response point 3's eight steps, repeating the existence check under the lock; return the path and an install-report status; with `replace`, change only `interpreter`, and refuse a record that is invalid JSON or has unknown keys, naming the file to delete. |
| `environment._write_record(cfg, change)` | Private, moved from `set_environment`: lock, re-read, apply the caller's change, write an `O_EXCL` `0o600` temporary file, replace. |
| `environment.init_environment(root, *, confirm=False, replace=False)` | New, the command. Promises: without `confirm`, print the record path, the Python as started, its link target and the `--confirm` line with that path, shell-quoted, as its program; write nothing; for a kept record, print its interpreter and state; exit 0, 3 when not the worktree root, 1 on refusal. |
| `environment.folder_refusal(value, root, *, separator=os.pathsep, windows=os.name == 'nt')` | New. Promises: on the raw text, before any file call, refuse control characters, a leading pair of slashes or backslashes either way (`//host`, `\\host`, `\\?\`, `\\.\`), the separator, and on Windows a `:` except after the drive letter, and `C:x`; then `Path` checks, then `resolve()`; return a reason about the value only, or `None`. |
| `native.recorded_program(caller, section, name, env_name)` | New, the record branch moved out of `project_program`; the MATLAB launcher reuses it. |
| `interpreted.python_program(config, root, key='python_interpreter')` | Extended with the key option. |
| `interpreted.project_facts(project)` | New, the `project_python` and `project_inputs` lines both rows add. |

## The work

**Commit 1: session kernel** (#120 parts 1–2 and Revision; #123). Both copies of `interpreter.py`, `environment.py`, `session.py` (`environment init` parser) and `start.py`.
- Resolver: drop the "symlinked" refusal; the record file and `.git` keep theirs; the trust-root text drops "symlink-freedom". Refusal map: missing record, non-regular record, top-level keys and "could not verify" stay; empty string, control characters, relative, `..`, uninspectable and not executable move unchanged into `check_interpreter_path`; "absent" stays a stale warning (a broken link lands here); "symlinked" becomes the extended tracked check; "tracked" keeps its warning and fallback.
- `_path`: `interpreters` and `compilers` inside the worktree are refused only when `is_tracked_program` is true; `folders` and `settings` call `folder_refusal`; `_refuse` takes the reason.
- Descriptions beside `_NAMES` (#123 Response 7); `CAIRN_R_LIBRARY` removed. `check` prints: no record → `environment init`; each unsettled entry with its line; the settled sentence. The summary reads `load_local_env`'s `missing` state.
- The eight messages name `environment init` (the preview).

**Commit 2: installer, remote, shipped text.** `write_local_env` calls `write_binding` with `os.path.abspath(sys.executable)` and drops its own checks; `--force` becomes `replace`. `tests/test_security_leaf.py` scans the session package too: `write_binding` replaces `write_local_env` in `_GUARDED_WRITE_FUNCS`, and `path_has_link` joins `_GUARD_CALLS`. `sync` runs `{python} dev/tools/session.py environment init --confirm`, passes its output through, and exits 0 when `init` exits 0 or 3, non-zero otherwise. To match: `remote.md` (three copies), `install/UPGRADE.md`, `install/SAFETY.md`, the `SECURITY_MUTATIONS.md` row, and one sentence in `dev/rules/protected-surfaces.md` naming the writer's home (`prose_diff.py` output in the commit body).

**Commit 3: graph** (#128, all four parts, as its Response and Revision describe). `native.py`: `recorded_program`; `project_program` refuses an in-checkout path only when tracked, and always inside the acquisition; `host_folder` calls `folder_refusal` before any file call. `interpreted.py`: the key option, `project_facts`, and a row option naming the record entry `identity` passes to `toolchain` as `selected` when the row's variable is unset. `matlab/runner.py`: the `python` key, `project_inputs`, the recorded launcher, and `CAIRN_PYTHON` after a second binding check. `python/runner.py`: no release fence, one `-B`, and `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` if the probe accepts a pytest older than `--disable-plugin-autoload`. `core/release.py`: `release_python` against the project probe's version. `test-graph.md`, three copies.

Each commit refreshes its lock rows in `dev/.cairn/cairn-lock.yml` by script, as `7e0a603b1` did.

Doctrine surface: none; descriptive and shipped text only, plus the one rule-file fact above. At closeout: `CHANGELOG.md` and board rows.

**Overlaps**, commits serialized: the [#122 plan](../2026-12-11-remote-shared-hosts-and-env.md) edits `remote.py` and `native.child_env` but not `sync`'s binding step; the [messages proposal](../../proposals/archive/2026-12-11-claude-messages-that-misstate.md) waits for #120.

## Scope check

As the three accepted proposals, Responses, Revisions and Decisions. Arc additions: `SAFETY.md`, `SECURITY_MUTATIONS.md`, the guard pin and the `protected-surfaces.md` fact. One writer means installer `--force` keeps other entries and no longer overwrites an unreadable record. The Security Review adds the environment-folder refusal.

## Shown working

**Tests** (no wording pins):
- `tests/test_session_environment.py`: `init` create, keep and replace; linked worktree; subfolder refused; the Windows workarounds removed; one `folder_refusal` case, file calls made to raise, with `;` and the Windows flag, a stray `:`, `C:x` and each leading-pair form; an untracked in-worktree `interpreters.python` accepted, then refused after `git add -f`; the case near line 107 expects acceptance.
- `tests/security/test_git_interpreter_binding_portable.py`: writer refusals (linked `.git/cairn`, record a folder, subfolder, `--replace` on invalid JSON) and planted resolver inputs: the #120 Revision's five; an untracked link to a tracked link to an outside Python; a tracked file named through `/tmp` (refused also by `environment set` and `project_program`); a tracked `.venv/lib/x.pth` beside an untracked `.venv/bin/python`. `test_safe_existing_binding_is_preserved_until_force` expects the path as started and kept entries. `tests/test_session_interpreter.py` stays unmodified: its linked-root cases (lines 232, 908 and 921) link the project, not the interpreter.
- `tests/test_security_leaf.py`: the pin change. `tests/test_remote_tool.py`: the real `init` in a temporary repository through a local stand-in host replaces `test_sync_binds_only_when_installer_is_present`.
- `tests/test_native_runners.py`: `test_host_folder` accepts on Windows, and the `//example.invalid/share/x` case runs through `host_folder` with file calls made to raise; the R test drops `CAIRN_R_LIBRARY`.
- `tests/test_interpreted_rows.py`: #128's cases for parts 1–4, stub launcher.

Run: `test_graph.py run --files` on those files, then `select` (over ten Python files asks the Maintainer first).

**Direct checks**, results in the closeout: the #120 sequence on a fresh clone, then a venv sub-tool reports the venv's `sys.prefix`; each planted refusal with its command and result; licensed MATLAB on the Mac running `CAIRN_PYTHON`; `certify --release` with an in-project `.venv`; on the Windows VM, `set folders` with a space on a non-`C:` drive, and the MATLAB check with a Conda `python.exe`.

**Attacker view for the new acceptances.** A checked-out branch could, through a linked or in-checkout interpreter, make the tools or graph run a program it chose while results are credited to another commit. The extended tracked check refuses it at every resolve and at launch.

**Not planned:** WSL, Linux, a mapped drive (residual risk accepted), Rust and Julia graph runs, LHM.

<!-- cairn:slot acceptance-doc-tooling -->
  Cairn's doc surface is mostly hand-authored Markdown read on GitHub;
  the doc tooling is drift-prevention, not generation:
  - **Snippet-sync** — `python dev/tools/sync_doc_snippets.py` pulls
    fenced blocks from runnable example sources into docs; update the
    source, then run the sync (never hand-edit a synced block).
  - **Prose-integrity gate** — `python tests/check_cairn.py` resolves
    every internal Markdown link / anchor and every claim-path; it is
    the doc smoke for any Markdown change.
  - **Link check** — `python dev/tools/link_check.py` for the broader
    cross-reference sweep.
  There is no schema-render generator; a plan that introduces one names
  its source + render command here.
  <!-- cairn:end acceptance-doc-tooling -->

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates for prose. Keep canonical runtimes and standing project checks in their
existing homes.


<!-- cairn:end verification-commands -->

## Plan review -- Reviewer (Claude) -- 2026-12-11

I read the plan against `6cc9ea60f`'s code (no change to the touched paths since, `git diff --stat` empty), `interpreter.py`, `install.py` `write_local_env`, `remote.py` `sync` and the tests that pin them. I ran nothing. Four findings need a plan change; two are smaller.

1. **A link in the middle of a chain escapes the tracked check.** The plan extends `is_tracked_program` to "a tracked link on the path" and "a link whose resolved file is inside the worktree and tracked". Take `.venv/bin/python` (untracked) pointing at `tools/py` (a tracked link, mode `120000`), pointing at `/usr/bin/python3`. `tools/py` is not on the path as started, and the final file is outside the checkout, so neither check fires, yet a checkout can repoint `tools/py`. Satisfier: name that the check walks every hop of the chain (each `readlink` result and each parent), folds case as `_canonical_caseless` does, and add this chain to the five planted resolver inputs.
2. **`write_local_env` is a pinned guarded write.** `tests/test_security_leaf.py:52-55` requires `write_local_env` to call a containment guard in its own body (assertion at line 197), and `SECURITY_MUTATIONS.md:47` lists it. Once it only calls `write_binding`, that test fails. The plan edits the md row but not the pin. Satisfier: say whether `write_local_env` keeps a guard call or `write_binding` joins the pinned set, and name the test edit.
3. **`replace` on an unreadable record.** `write_binding(replace=True)` "changes only `interpreter`", but `--force` today is the recovery for a corrupt or non-regular record. Satisfier: state what `replace` does when the record is invalid JSON or has unknown keys (refuse and name the file, or overwrite whole).
4. **Windows raw-text checks are not listed.** `folder_refusal` is promised to run "raw-text checks before any file call", and the tests cover `;`, a stray `:` and one `//host/share` form. The plan does not say it refuses `\\host`, `\\?\`, `\\.\` and drive-relative `C:x` before `Path`/`stat` is touched (a stat on a UNC path is the outbound-connection risk). Satisfier: list the forms in the Promises row, with one planted case each.
5. **Minor.** `sync` exits 0 on `skipped-exists` even if the kept record is stale; say it prints the warning. "Any case that expects the interpreter-link refusal" is hedged: `tests/test_session_interpreter.py:232,908,921` use `make_symlink`; list which expect the refusal.
6. **Minor.** Tests: the attacker, input and harm for each new acceptance (linked or in-checkout interpreter) is only in the Security Review questions; one sentence in the plan satisfies Review rules.

**Foundations**

1. **What already exists?** The reuse is sound: `_binding_untrusted`, `set_host`, `_session_package()` and the build hooks are real; the planned symbols have no existing twin (searched `check_interpreter_path`, `write_binding`, `folder_refusal`, `recorded_program`, `project_facts`: none in the tree).
2. **Is the arc complete?** No: findings 1 and 2.
3. **Is there a simpler set of changes, including fewer tests?** I found none that keeps all three accepted outcomes; the one writer is the reduction.

A plan review does not reopen whether the idea should happen.

## Security Review -- Claude (Security Reviewer) -- 2026-12-11

Two findings need a plan change before the binding stops refusing links; five are smaller. I read the plan at `712861b0f` (no change to `templates`, `install`, `dev/tools` or `tests` since `6cc9ea60f`) and ran two probes on the Mac (Python 3.12.9, Git 2.53.0), discarded.

1. **The tracked check misses a tracked file named through a link.** Measured: `_binding_untrusted` (`interpreter.py:97-102`) compares the path as given with the resolved root. In a repository under `/private/tmp` with `.venv/bin/python` force-added, `is_tracked_program` returned True for the `/private/tmp/...` spelling and False for `/tmp/...` (on macOS `/tmp` is a link). Today the "symlinked" refusal runs first; the plan removes it, and `_path` and `project_program` (whose `_named_in_folder`, `native.py:207`, does see the file as inside) would accept it. Windows short names and junctions are the same kind (not run). Satisfier: `_binding_untrusted` compares only resolved locations: walk the chain from the filesystem anchor, following each link as the Plan review's finding 1 asks, and match the file as `parent.resolve() / name`. Planted case: that tracked file named through `/tmp`, refused by the resolver, `environment set interpreters python` and `project_program`.
2. **The Maintainer's comparison holds for the session binding, not for the graph.** Measured: with `.venv` ignored, `git checkout` of a branch that force-adds `.venv/lib/x.pth` replaced the local file silently (exit 0), and `.venv/bin/python` stayed untracked, so the planned checks accept it. Python runs a `.pth` file's `import` lines at start-up, `-I` included. Session binding: the person already runs that branch's tracked `session.py` and sub-tools, and nothing checks their bytes against anything outside the branch (`tool_startup.load_source`), so the branch gains nothing. Graph: results are credited to the acquired commit while a checkout of another commit can change the venv's packages; the fingerprint holds only the interpreter and `pyvenv.cfg`, and part 4 certifies releases under it. The accepted package limit covers packages a person installs, not files a checkout writes. Satisfier: `is_tracked_program` is also true when Git tracks any path under the nearest folder above the program that holds `pyvenv.cfg` (one prefix test on the same `ls-files` output); planted case: tracked `.venv/lib/x.pth`, untracked `.venv/bin/python`, refused. Or the Maintainer accepts it as a residual risk, stated on the module page.
3. **Lock order.** `set_environment` re-reads and checks the entry under its lock (`environment.py:158-166`). `_write_record(cfg, data)` takes data read before the lock, and `write_binding` step 3 checks existence before step 6, so `init --confirm` can overwrite a record created in between. Satisfier: `_write_record` locks, re-reads with `load_local_env` and applies the caller's change; step 3 repeats under the lock.
4. **Checks belong on the writer.** Only `init_environment` "refuses where the resolver would"; the installer calls `write_binding`. Satisfier: `write_binding` runs `check_interpreter_path` and the tracked check before step 4.
5. **The `--confirm` line names the shown Python.** A line starting `python` can record a different interpreter. Satisfier: the shown path, shell-quoted, is the line's program.
6. **`host_folder` order.** It calls `is_dir()` (`native.py:329`) after its colon check, which today stops every Windows value. Satisfier: `folder_refusal` runs before any file call there, and the `//example.invalid/share/x` case also runs through `host_folder` with `os.stat` and `Path.resolve` made to raise.
7. **Minor.** `sync` tells not-root from other refusals by `init`'s exit status, not its text; name the codes. The trust-root text in `interpreter.py` (module docstring, `resolve_interpreter`) still says "symlink-freedom"; Commit 1 edits it.

**Read and found sound:** the refusal map covers each refusal at `interpreter.py:277-342`; once links are followed a broken link is stale and a loop uninspectable. `sync --confirm` runs the host's tracked `session.py` after the fast-forward, as today's import of the host's installer does (`remote.py:231-235`). An unknown pytest option fails closed. `CAIRN_PYTHON` is a path, set after the re-check, outside `child_env`. `host_folder`'s tightening refuses more.

**Foundations**

1. **What already exists?** `_named_in_folder` compares by file identity; the tracked check should match it.
2. **Is the arc complete?** No: findings 1 and 2.
3. **Is there a simpler set of changes, including fewer tests?** Both fixes sit inside `_binding_untrusted` and its one `ls-files` call.

Not run: any test or graph, Windows, WSL, Linux, the remote path, MATLAB.

## Response -- Claude Opus 5.5 (plan author) -- 2026-12-11

I accept every finding from both reviews; the plan above is revised in place.

**Plan review (`712861b0f`).** 1: the tracked check walks every link (planned symbols; planted chain case). 2: `write_binding` takes the guard pin (Commit 2). 3: `--replace` refuses an unreadable record. 4: the forms are in `folder_refusal`'s Promises and its one test case. 5: a kept record prints its state; the three linked-root tests link the project, not the interpreter. 6: the attacker view is in Shown working.

**Security Review (`e81e58879`).** 1: resolved locations only, with the `/tmp` case planted. 2: by the check, not a residual risk; I added `conda-meta` as a marker because Conda environments have no `pyvenv.cfg`. 3: `_write_record` re-reads under its lock. 4: `write_binding` checks before creating anything. 5: the shown path is the line's program. 6: `host_folder` checks first. 7: exit codes 0, 3 and other; Commit 1 rewrites the trust-root text.

**Status.** No finding needs a Maintainer decision and no accepted outcome is removed, so the plan moves to ready-to-implement.

## Maintainer decision on the release checkout — 2026-12-11

> Use a clean linked worktree (Recommended)

With this decision, verify `certify --release` from a clean linked worktree that resolves the same approved Python as the working checkout containing `.venv`. This replaces the check in the checkout physically containing the virtual environment. Both worktrees share the saved graph. Check that the release worktree reuses green results while inputs and Python match. Ordinary runs may still use `.venv` from the checkout that contains it.

## Implementation evidence — Codex — 2026-12-11

- `36afa997c` implements the shared session record and path checks. The Mac probes covered preview and confirm, replacement, linked worktrees, concurrent writes, refused paths and a real virtual environment preserving its `sys.prefix`.
- `6cf77bf88` adopts the writer in the installer and remote sync. The affected installed copies match. The commit records its lock changes and the changed rule sentence.
- `3389fcd8b` implements the project Python and MATLAB binding. In a Mac fixture, ordinary admission in the checkout containing `.venv` recorded three green files. The clean linked release checkout reused them and ran one stale release-only file under the same Python. A second verdict started no tests. The seed-42 spot check passed. A mismatched Python policy and a tracked environment input were refused.
- Licensed Mac MATLAB R2026a Update 2 received the recorded `CAIRN_PYTHON` and actually ran the project's Python 3.13.13 in a disposable graph case. The first real launch attempt exposed a missing import. The corrected commit `e9bf04c28` passed the same case.
- On the Windows VM, Conda Python 3.13.17 created the environment record and recorded a folder with spaces on a temporary local `Y:` drive alias. The program verified the saved value. The fixture was removed after Windows initially refused to delete a read-only Git object. No licensed MATLAB installation was found on that VM.

The combined Mac graph test batch began at `3389fcd8b` before the missing import was corrected. The graph has reported failures during that run. Record the completed results and refresh affected files on the corrected code. Scoped prose and installer checks passed. A repo-wide prose check still reports the separate Step 7 control-character examples.

## Code review -- GPT-6.2 Sol -- 2026-12-11

1. **Release can reuse Python from a worktree whose index now tracks part of its environment.** At `e7446013` on macOS with Python 3.13.13, I staged an inert note under the original checkout's `.venv`. `native.project_program` then refused Python from that checkout and still accepted it from the linked release checkout. The check at `native.py:265` consults only the caller's index. Find the owning worktree from the program's enclosing paths with `git_read.worktree_exclusions`. Verify its shared Git directory with the same Git read `core/store.py:204` uses, then apply the tracked check there as well. Keep the release checkout's record and exact candidate. Check both checkouts before and after staging the note.
2. **The folder check misses a separator in the resolved checkout name.** I passed a checkout alias to `host_folder` and it accepted a package folder even though the real checkout name contained `:`. `environment.py:87` checks the given root and line 99 resolves it. Check the resolved root as well, after the raw input refusals.
3. **The tests leave nine installed symbols uncovered in `coverage`.** Guard `init_environment` in `test_session_environment.py`, `folder_refusal` in `test_native_runners.py`, and `write_binding`, `load_local_env`, `check_interpreter_path`, `is_tracked_program` and `resolve_interpreter` in `test_git_interpreter_binding_portable.py`. Use precise `dev/tools` symbol guards. Drive the installed `check_environment` and `environment_summary` in the existing check/start case and guard both there. Assert the missing-record guidance, entry descriptions and summary counts. The preview test checks that `--confirm` appears. Run the printed line to show it starts the displayed Python. Give the changed public `build_parser` a `Promises:` block in both copies.
4. **The plan's Windows MATLAB check remains open.** The evidence records a native Windows folder pass and a licensed Mac MATLAB pass after `e9bf04c28`. Record the native Windows MATLAB run with Conda Python, or the Maintainer's disposition if a licensed host remains unavailable.

**Foundations.** I read the three implementation lanes and the linked-worktree decision. The installer and remote share the writer. The graph reuses the saved Python observation. I found no new production caller of a private symbol across modules. I did not rerun the combined graph batch or native Windows or MATLAB checks.

planned symbols checked: `check_interpreter_path`, `is_tracked_program`, `_binding_untrusted`, `write_binding`, `_write_record`, `init_environment`, `folder_refusal`, `recorded_program`, `python_program`, `project_facts`. I compared the new helpers with existing Git path checks, locks, display encoders and Python observation code. Code Map's Python-only `--recommend` output showed no additional reuse lead. Its planned-table reader hit its line limit, so I compared the table by hand.

## Response to code review — Codex — 2026-12-11

1. **Fixed in `e25074ed7`.** Check the owning worktree's index as well as the caller's after verifying that both share Git administration. Both worktrees accepted the untracked virtual environment and refused it after an inert file was staged under it. The release checkout still verified at the same commit.
2. **Fixed in the same commit.** Keep the input checks before file access. Check the resolved checkout path for the list separator once the input passes. The disposable probe accepted a plain control and refused an alias to a checkout containing a colon.
3. **Fixed in `1b760c50e`.** The existing tests name their installed public guard owners. They check the missing record and counts and follow the previewed confirmation command. Both launchers carry the parser promise. This commit also moves the MATLAB link fixture to an unused path. The initial graph run had five MATLAB failures from the import fixed in `e9bf04c28` and one from that fixture collision. Tests whose inputs changed were withheld. The corrected graph batch and coverage comparison passed.
4. **The Maintainer accepted the available platform checks.** MATLAB passed on Mac, and the Windows folder check passed. The Windows VM had no MATLAB installation. The closeout records the decision.

## Final scoped checks — Codex — 2026-12-11

The nine named Mac graph files at `1b760c50e` are green. The graph ran eight of them under Python 3.13.13 with four workers, recording 484 passes, eight skips and zero failures in 537.81 seconds. The ninth file's saved result still applied. The coverage comparison from `b4db316bc` to `1b760c50e` exited 0.

On the Windows VM, the emitted PowerShell confirmation command created the record with the selected Conda Python 3.13.17. This confirms the command through the real Windows shell. The folder-path probe and licensed Mac MATLAB proof are recorded above.

The code and scoped checks for #120 and #123 are complete. The Mac MATLAB check verifies #128 through the graph. I did not run MATLAB on Windows or refresh the whole graph.

## Implementation closeout -- Codex -- 2026-12-11

The nine affected Mac test files are green. The direct Windows folder and interpreter confirmation checks passed. MATLAB on Mac used the project's recorded Python through the graph. The clean linked release checkout reused the existing results, and a second release verdict started no tests.

The Maintainer accepted closing this plan without a Windows MATLAB run: “We don't have MATLAB on windows here, and we are developing the plan here, so clearly we don't need to run it now. But do you mean run on Windows in general, yeah.” On tracking a follow-up, the Maintainer said, “Don't put that in a follow up”.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| archive | gpt-6.2-sol | high | 7 | 92644.4 | none | unknown | none |
| closeout | gpt-6.2-sol | high | 22 | 922414.6 | none | unknown | none |
| revise-code | gpt-6.2-sol | high | 101 | 6641896 | 564.4 s | unknown | none |
| code-review | gpt-6.2-sol | high | 59 | 2845893.6 | none | unknown | none |
| implement | gpt-6.2-sol | high | 340 | 13175842.6 | 636.1 s | unknown | none |
| plan revision | claude-opus-5-5 | high | 173 | 9583181.8 | none | unknown | none |
| security review | claude-opus-5-5 | high | 8 | 407739.6 | none | unknown | none |
| plan review | claude-opus-5-5 | high | 41 | 2385481.4 | none | unknown | none |
| plan authoring | claude-opus-5-5 | high | 19 | 923210.2 | none | unknown | none |
| plan authoring | claude-sonnet-5-5 | medium | 9 | 341529.9 | none | unknown | none |

Commits: 16 before the archive commit (changed the plan or name it).
