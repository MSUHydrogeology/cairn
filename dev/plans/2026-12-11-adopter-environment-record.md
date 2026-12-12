# Plan: Let adopters create the environment record, record folders on Windows, and run the project's Python

**Source proposal**: [#120](../proposals/archive/2026-12-11-claude-adopter-environment-record.md), [#123](../proposals/archive/2026-12-11-claude-environment-folders.md) and [#128](../proposals/archive/2026-12-11-claude-native-runs-see-the-project-python.md), each accepted at heavy tier on 2026-12-11, one plan with one Security Review
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (the interpreter binding, its readers and writer, and shipped Python templates are high-risk); `dev/agent_collaboration.md` > "Review rules" (an attacker for each new refusal), "Working tree and commits" (functional prose by exact replacement), "Verification" and "Cairn Plain Language" rule 12; `dev/rules/testing.md`

## Build summary

An adopter creates the environment record with `session.py environment init`, the record and the test graph accept the project's own Python (a virtual environment's `bin/python`, inside the checkout if Git does not track it), folder values work on Windows, and MATLAB tests receive the project's Python as `CAIRN_PYTHON`.

Terms. *The record* is `cairn/local-env.json` in the worktree's Git administration folder. *The binding* is its `interpreter` entry, the Python the session tool runs sub-tools under. A *virtual environment* (venv) is a folder with its own `bin/python`, on Mac and Linux a link to a base Python; started by its own path it finds the venv's packages.

## What exists

Read at `6cc9ea60f`; nothing run. The template and `dev/tools` copies of every Python file changed here are identical (`cmp`).

- **Session kernel** (`templates/skills/_lib/_session/`, byte copies in `dev/tools/_session/`). `_binding_untrusted` reads `git ls-files --stage` and already refuses a tracked file or a path under a submodule (mode `160000`). `_git_binding_path` and `load_local_env` find and read the record. `set_host` is the preview-then-`--confirm` pattern to copy.
- **Installer.** `write_local_env` has its own Git discovery and records the resolved Python; `--force` rewrites the whole file. `_session_package()` in `install/_scaffold/install.py` already loads `templates/skills/_lib/_session/` from Cairn's checkout by file path, which answers #120 Response point 4's loading question.
- **Graph** (`templates/modules/default-on/_test_graph/`, twins under `dev/tools/_test_graph/`). The proposals' readings hold at this commit; `build.py` shows the `program_keys` and `project_inputs` hooks the MATLAB row copies.

**Planned symbols.**

| Symbol | Job |
|---|---|
| `interpreter.check_interpreter_path(value, shown_cfg)` | New, moved out of `resolve_interpreter` so the writer and resolver share it. Promises: refuse a non-string, control characters, a relative path, `..`, an uninspectable path or a non-executable file; return `present` or `absent`; follow links. |
| `interpreter.is_tracked_program` | Extended: also true for a tracked link (mode `120000`) on the path, or a link whose resolved file is inside the worktree and tracked. |
| `interpreter._binding_untrusted` | Extended the same way; still one `ls-files` call. |
| `environment.write_binding(root, interpreter, *, replace=False, dry_run=False)` | New, the one writer. Promises: the eight steps of #120 Response point 3 in order; return the path and `installed`, `skipped-exists`, `skipped-not-root`, `skipped-no-worktree` or `dry-run`; with `replace`, change only `interpreter`. |
| `environment._write_record(cfg, data)` | Private, moved from `set_environment`: lock, `O_EXCL` temporary file at `0o600`, replace. |
| `environment.init_environment(root, *, confirm=False, replace=False)` | New, the command. Promises: without `confirm`, print the record path, the path as started, its link target and the exact `--confirm` line, writing nothing; refuse where the resolver would. |
| `environment.folder_refusal(value, root, *, separator=os.pathsep, windows=os.name == 'nt')` | New. Promises: raw-text checks before any file call, then `Path` checks, then `resolve()`; return a reason naming only facts about the value, or `None`. |
| `native.recorded_program(caller, section, name, env_name)` | New, the record branch moved out of `project_program`; the MATLAB launcher reuses it. |
| `interpreted.python_program(config, root, key='python_interpreter')` | Extended with the key option. |
| `interpreted.project_facts(project)` | New, the `project_python` and `project_inputs` lines both rows add. |

## The work

**Commit 1: session kernel** (#120 parts 1–2 and Revision; #123). Both copies of `interpreter.py`, `environment.py`, `session.py` (`environment init` parser) and `start.py`.
- Resolver: drop the "symlinked" refusal; call `check_interpreter_path`; record file and `.git` keep their link refusals. Where each refusal goes: missing record, non-regular record, top-level keys and "could not verify" stay in the resolver; the empty-string, control-character, relative, `..`, uninspectable and not-executable refusals move unchanged into `check_interpreter_path`; "absent" stays a stale warning (a broken link lands here); "symlinked" is replaced by the two tracked-link checks; "tracked" keeps its warning and fallback.
- `_path`: `interpreters` and `compilers` inside the worktree are refused only when `is_tracked_program` is true; `folders` and `settings` call `folder_refusal`; `_refuse` takes the reason.
- Description table beside `_NAMES` (#123 Response 7 wording, meanings confirmed by the Decision); remove `CAIRN_R_LIBRARY`.
- `check` order: no record → name `environment init`; each unsettled entry with its line; the settled sentence (#123 Response 8). The summary uses `load_local_env`'s `missing` state.
- The eight messages name `environment init` (the preview).

**Commit 2: installer, remote, shipped text.** `write_local_env` calls `write_binding` through `_session_package()`, passing `os.path.abspath(sys.executable)`; its own discovery and checks go. `--force` becomes `replace`, so it now keeps other entries. `sync` runs `{python} dev/tools/session.py environment init --confirm`, passes its output through, exits 0 for not-root or an existing record and non-zero for any other refusal. `remote.md` (template, `dev/modules/`, `dev/.cairn/base/dev/modules/`), `install/UPGRADE.md`, `install/SAFETY.md` (the rebind sentence) and `install/_scaffold/SECURITY_MUTATIONS.md` (the writer row) change to match. One sentence in `dev/rules/protected-surfaces.md` names the writer's new home, with `prose_diff.py` output in the commit body.

**Commit 3: graph** (#128, all four parts). `native.py`: `recorded_program`; `project_program` refuses an in-checkout path only when tracked, and always inside the acquisition; `host_folder` raises `ValueError` from `folder_refusal`. `interpreted.py`: the key option, `project_facts`, and a row option naming a record entry that `identity` passes to `toolchain` as `selected` only when the row's variable is unset. `matlab/runner.py`: `program_keys = {'python'}`, `project_inputs`, the recorded launcher with #128 Response 2's refusal, and `_execute` checks the binding again and adds `CAIRN_PYTHON`. `python/runner.py`: the release fence goes; no second `-B`; check which pytest added `--disable-plugin-autoload` and set `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1` instead if the probe accepts older. `core/release.py`: `release_python` is compared with the project probe's version when `python_interpreter` is set. `test-graph.md` (three copies): #128 parts 1–3 and Response points 1, 3, 4 and 5.

Each commit refreshes its lock rows in `dev/.cairn/cairn-lock.yml` by script, as `7e0a603b1` did.

Doctrine surface: none; descriptive and shipped text only, plus the one rule-file fact above. At closeout: `CHANGELOG.md` and board rows.

**Overlaps.** The [#122 plan](2026-12-11-remote-shared-hosts-and-env.md) edits `remote.py` and `native.child_env`; it leaves `sync`'s binding step to this plan. The [messages proposal](../proposals/2026-12-11-claude-messages-that-misstate.md) waits for #120. Commits are serialized with both.

## Scope check

As the three accepted proposals with their Responses, Revisions and Decisions. Added to complete the arc, without changing scope: `SAFETY.md`, `SECURITY_MUTATIONS.md` and the `protected-surfaces.md` fact. Installer `--force` now keeps other entries, which follows from one writer.

## Shown working

**Tests** (no wording pins):
- `tests/test_session_environment.py`: `init` create, keep and replace; linked worktree; subfolder refused; the Windows workarounds (near lines 36 and 64) removed; one parameterized `folder_refusal` case passing `;` and the Windows flag, a stray `:`, and `//example.invalid/share/x` with `Path.resolve` and `os.stat` made to raise; an untracked in-worktree `interpreters.python` accepted and refused after `git add -f`; the case near line 107 now expects acceptance.
- `tests/security/test_git_interpreter_binding_portable.py`: writer refusals (linked `.git/cairn`, record a folder, subfolder) and the #120 Revision's five planted resolver inputs; `test_safe_existing_binding_is_preserved_until_force` expects the path as started and kept entries. `tests/test_session_interpreter.py` passes unmodified except any case that expects the interpreter-link refusal, each listed with its reason in the commit body.
- `tests/test_remote_tool.py`: `test_sync_binds_only_when_installer_is_present` replaced by a run of the real `init` in a temporary repository through a local stand-in host.
- `tests/test_native_runners.py`: `test_host_folder` accepts on Windows; the R test drops `CAIRN_R_LIBRARY`.
- `tests/test_interpreted_rows.py`: #128's listed cases for parts 1–4 with a stub launcher.

Run with `test_graph.py run --files` on those files, then `select` for the rest (over ten Python files asks the Maintainer first).

**Direct checks**, results in the closeout: on a fresh clone, the #120 sequence, then in a venv a sub-tool reports the venv's `sys.prefix`; each planted refusal with its command and result; licensed MATLAB on the Mac with a setup that runs `CAIRN_PYTHON`; `certify --release` on a temporary project whose `python_interpreter` names an in-project `.venv`; on the Windows VM, `set folders` with a space and a non-`C:` drive, and the MATLAB check with a Conda `python.exe`.

**Security Review questions**: the resolver diff first, against the refusal map above; the Maintainer's comparison of an ignored `.venv` with the tracked sub-tools; the tracked-link checks; `folder_refusal`'s order and `host_folder`'s tightening; `sync` passing `--confirm`; the release fence; `CAIRN_PYTHON` reaching the MATLAB child.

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

## Code review -- <reviewer> -- <YYYY-MM-DD>

One review of the code, in the same form. Does every new or changed public function carry a `Promises:` block, and is any function or method called from outside its module, file or class (not counting tests) still named private?

Compare the symbols actually added with the planned symbols list. For each
unplanned symbol, make the same comparison using shared words and, where the
architecture-review module is installed, code-shape leads from `--recommend`.
Record "planned symbols checked:" followed by the entries found, or "none".

## Implementation closeout -- <agent> -- <YYYY-MM-DD>

Whether it works, what was not done, and where each leftover went. Write each
leftover as `Remaining: <what>`, ending `Home: <issue, board row, proposal or
the Maintainer's quoted word>`. What changed and the checks run go in the commit
messages.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
