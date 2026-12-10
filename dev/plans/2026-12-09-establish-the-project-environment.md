# Plan: Settle the project environment once, and let later agents read it

**Source proposal**: dev/proposals/archive/2026-12-09-claude-establish-the-project-environment.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`, `dev/rules/testing.md`

Heavy tier, as the Decision fixed it (the Maintainer, 2026-12-09: "I accept the proposal as written (for the environment one)."). The Security Review's main targets are in "Security Review targets" below.

## Order against the three sibling plans

Three plans are written at the same time. Their proposals are read; their plan files do not exist yet, so the shared files below come from the proposals' own lists and are to be re-read when those plans appear.

- **The graph trusts what the project trusts** (`dev/proposals/2026-12-09-claude-graph-trusts-what-the-project-trusts.md`). It shares the order of authority with this plan (project table says what, this record says where, a variable overrides for one run). **This plan's reader (steps 2 to 5) lands first**, because the graph plan's Python row and compiler lookups need something to read. The graph plan then makes every edit inside `dev/tools/_test_graph/`: `languages/native.py` (`toolchain`), `languages/python/runner.py`, `languages/build.py`, the runner fingerprint and the module page `dev/modules/test-graph.md` with its template twin. **This plan edits no file under `_test_graph/`.** The proposal's rule "a changed recorded interpreter or compiler needs a canary first, once" is therefore carried by the graph plan's fingerprint; step 9 here adds one joint test after both have landed. This is my reading of two proposals that each say "neither is a prerequisite"; the coordinator should confirm it.
- **Fold the runners' execute steps** (`dev/proposals/2026-12-09-claude-fold-runner-execute-steps.md`). No file in common. It edits `interpreted.py`, the Python, Rust and MATLAB runners, `reference-model/build_engine.py` and its `build.json` files; this plan touches none. It may land in any order.
- **Ship release certification** (`dev/proposals/2026-12-09-claude-ship-release-certification.md`). The shared file is `install/_scaffold/config.py` (its `InstallSpec` rows), and possibly `dev/modules/test-graph.md`'s twin pair if either plan rewrites a paragraph the other cites. Edits there are exact replacements, re-read at the tip before each commit. No order is needed.
- This plan starts after the test-coupling plan's reader steps (`dev/plans/2026-12-09-test-coupling-in-the-test-graph.md`) only in that both touch `install/_scaffold/config.py`; the same exact-replacement rule applies.

## Build summary

A project's interpreters, compilers, folders, VM launcher host, host settings and credential locations are recorded once, with the Maintainer's confirmation, in the existing `local-env.json` in the Git administration folder, and every later agent and tool reads that record instead of improvising.

Proposed paths:
- `dev/tools/_session/environment.py`
- `templates/skills/_lib/_session/environment.py`
- `tests/test_session_environment.py`

## What exists

Read at `21d31fd33`; nothing was run.

- **The one record today.** `install/_scaffold/install.py` `write_local_env` (line 531) writes `{"interpreter": <path>}` to `<git admin>/cairn/local-env.json`, mode 0600, by writing a temporary sibling and renaming it. It does not overwrite an existing file unless forced, refuses links, and skips a folder that is not exactly a Git worktree root. `install/_scaffold/SECURITY_MUTATIONS.md` lists it.
- **The one reader today.** `templates/skills/_lib/_session/interpreter.py` (391 lines; Cairn's copy `dev/tools/_session/interpreter.py` is the same file). `resolve_interpreter` finds the file through Git (`_git_binding_path`), refuses a link or a non-regular file, requires exactly one key, `interpreter`, and checks the path is absolute, has no `..` and no control character, is not reached through a link, exists (an absent one degrades with a warning), is executable, and is not tracked by Git (`_binding_untrusted`, one `ls-files` call). Its header says changes to schema, validation order, fallback or subprocess use take a Security Review. Its callers: `session.py`, `_session/start.py`, `_session/shared.py`, `_session/handoff.py`, `dev/tools/_intent/hooks.py` and `dev/tools/test_graph.py` (`_bound_interpreter`).
- **Tests that pin the one-key schema.** `tests/test_skills_install.py` (line 148: `set(data) == {"interpreter"}`), `tests/test_session_interpreter.py` (972 lines), `tests/security/test_git_interpreter_binding_portable.py` (436 lines).
- **The doctrine for the file.** `install/SAFETY.md` (the "Git administration and the pointer to it are trusted inputs" paragraph) says a binding that arrives with project files is never read, which is why the old `dev/.cairn/local-env.json` is not read. An ignore rule for that old path remains (`.gitignore` line 7, `install/_scaffold/config.py` line 1375, `dev/tools/claim_check.py` line 855).
- **Host facts today live elsewhere.** The graph reads each program from a `CAIRN_*` variable at each call (`CAIRN_CC`, `CAIRN_CXX`, `CAIRN_FC`, `CAIRN_JAVA`, `CAIRN_JAVAC`, `CAIRN_JUNIT`, `CAIRN_GSON`, `CAIRN_NODE`, `CAIRN_JULIA`, `CAIRN_JULIA_DEPOT`, `CAIRN_R`, `CAIRN_R_LIBRARY`, `CAIRN_RUSTC`, `CAIRN_CARGO`, `CAIRN_CARGO_HOME`, `CAIRN_MATLAB`; found in `dev/tools/_test_graph/languages/`, mostly through `shared.toolchain` and `shared.host_folder`). VM hosts live in `~/.cairn/vms.json` (`dev/tools/vm.py`: `load_hosts`; `_launcher_host` takes the host marked `"launcher": true`, else the only host, else refuses).
- **Where a question can be asked.** `dev/tools/_session/start.py` prints the resolved interpreter at session start. The installer runs mostly without a prompt (`cli.py` calls `write_local_env` with `dry_run` and `force`).
- **What is reusable.** The file finder, link checks and tracked-file check in `interpreter.py`; `contained.path_has_link`; `encoder.encode_display_path` for anything printed; the installer's atomic write (temporary file, then rename). The plan reuses these and adds no second file reader.

## The work

One commit per step, exact replacement, each commit refreshes the template twin and the lock rows it touches. Before editing for a step, declare it (`intent.py stage`) and claim its files. Every new function, private ones included, carries a `Promises:` docstring, and a private function called from another file becomes public. Doctrine surface: `AGENTS.md` (one reading rule, with its `templates/core/AGENTS.md` twin), `OPERATOR.md` (with twin), `install/SAFETY.md`, and `dev/rules/development-environment.md` (a pointer, Cairn's own checkout only). No change under `docs/methodology/`. Routed by layer per `dev/DOCUMENTATION_PLAN.md`: the reading rule to the governing layer, the build to the deliberation layer.

**The record's shape, fixed here for review.** `local-env.json` keeps `interpreter` (Cairn's own, checks unchanged). Optional further keys, each an object, from this list and no other: `interpreters`, `compilers`, `folders`, `hosts`, `settings`, `credentials`. An unknown key is refused, as today's unknown key is. An absent entry is "unsettled". An entry the human says does not apply is recorded as `{"not_used": true}`, so no one asks again. No entry is ever filled by default.

1. **Before.** Record the commit. Save to the scratchpad the current `local-env.json` on this machine (names only, not printed into chat), the output of `python --version` from the recorded interpreter, and the list of every caller of `resolve_interpreter` found by `git grep`. Check whether the installer's write guards (`_assert_git_binding_path`, `_assert_binding_parent_writable`) can be called from the session package; if they cannot, step 3's writer uses `contained.path_has_link` and the same temporary-file-then-rename write. The answer is written into this step. No shipped file changes.
2. **One validator, split from the interpreter.** In `interpreter.py`, move "find the file, refuse links and non-regular files, parse the JSON" into one function that `resolve_interpreter` and the new reader both call. `resolve_interpreter` keeps its checks, order and warnings exactly; only the one-key test becomes "`interpreter` present, other keys only from the fixed list". Existing tests stay unchanged except line 148 of `tests/test_skills_install.py`, which still passes because install writes only `interpreter`. This is a trust-root change and is the Security Review's first target.
3. **The section reader and the writer.** New `dev/tools/_session/environment.py` (and its template twin `templates/skills/_lib/_session/environment.py`, with an `InstallSpec` row beside `interpreter.py`'s in `install/_scaffold/config.py`, line 1344). It holds one function that returns the validated sections and one that records an entry. Validation per section:

   | Section | Entry | Checks | Read by, what it may cause |
   |---|---|---|---|
   | `interpreters`, `compilers` | name `[a-z][a-z0-9_-]{0,31}` to `{path, version}` | the same path checks as the interpreter (absolute, no `..`, no control character, no link, executable regular file, not tracked by Git, not inside the project); version text up to 64 printable characters | tools that run them: **runs a program**; an absent path is "stale", never replaced by a default |
   | `folders` | one of `code`, `run`, `packages`, `scratch`, `durable` to an absolute path | absolute, no `..`, no control character, not the filesystem root, not the home folder itself; never created or deleted by the reader | tools that **choose where to write**; no tool deletes a recorded folder from the record alone |
   | `hosts` | `launcher` to a host name | name matches `[A-Za-z0-9_-]{1,32}`; `vm.py` checks it against `~/.cairn/vms.json` | the VM tools: **choose a host** |
   | `settings` | a name from a fixed list (the `CAIRN_*` names in "What exists") to a value | the value is validated as the existing reader of that variable validates it (an absolute program path, or an absolute folder) | a helper that **sets that variable** in a child's environment, only for names on the list |
   | `credentials` | name to one of three shapes: an environment-variable name `[A-Z_][A-Z0-9_]{0,63}`, a keychain `{service, account}` (each up to 64 of letters, digits, `.`, `_`, `-`), or an absolute file path | checked at write time; anything else is rejected, including a long mixed-case token-shaped string | tools that look up the named variable or keychain item: **nothing else** |

   The writer records an entry only from a human's confirmed answer (the command takes the entry as arguments and prints what it will write). It writes atomically (mode 0600), refuses a link or non-regular target, and never prints the whole record into chat or a log. The session command is `python dev/tools/session.py environment show | check | set <section> <name> ...`, added to `session.py` (and its template twin). `show` prints names and states, never credential values (there are none) and not whole paths unless asked for one entry.
4. **The check.** `environment check` compares the record with the machine and reports, never repairs: a path that no longer exists, an interpreter or compiler whose version output differs from the recorded version, a folder that is missing, a host name not in `~/.cairn/vms.json`, and every unsettled entry. It exits 0 either way (a report, not a gate). `session-start` prints its one-line summary beside the interpreter line.
5. **Who asks, and where the rule lives.** One rule in `AGENTS.md` (and its twin): the agent running the session asks the human in chat, one question at a time, when a task first needs an unrecorded entry, proposes from what it finds, and records only a confirmed answer; an Operator may record an answer, since the file is untracked and per machine. `OPERATOR.md` gets one sentence saying how an Operator is asked. The installer does not prompt; after install it prints "environment unsettled: the agent will ask". `install/SAFETY.md` gets the value-rejection rule and the statement that sections are read only from the Git administration folder. `dev/rules/development-environment.md` gets a pointer for Cairn's own checkout.
6. **The VM launcher reads the record.** In `dev/tools/vm.py` `_launcher_host`: `"launcher": true` in `vms.json` still wins; with none marked, a recorded `hosts.launcher` that names a host in the file is used; otherwise today's rule. (`vm.py` is being shipped by another plan, `dev/proposals/archive/2026-12-09-claude-ship-the-vm-tool.md`; this step is one added arm, re-read at the tip.)
7. **Precedence, stated once.** The module text that describes the record says the order: the project's committed table says what; the record says where; an explicit `CAIRN_*` variable overrides the record for that run, and the result says so. This plan implements the "record" arm in the reader's return value only; graph lookups are the graph plan's.
8. **Install guidance and the old path.** `write_local_env` is unchanged (it writes `interpreter` only). Its message gains the line in step 5. The old `dev/.cairn/` path stays unread.
9. **After the graph plan lands.** One joint test: a recorded project interpreter whose version is changed on disk changes the graph's runner fingerprint, so a canary is asked for once. If the graph plan has not landed, this step waits and the plan is not archived.

## Security Review targets

- The `interpreter.py` split (step 2): that nothing in the order, the fallback or the warnings moved.
- What a recorded program can cause: a compiler or interpreter path is executed by a tool; the attacker is anyone who can write the Git administration folder or copy it (already a trusted input, `install/SAFETY.md`).
- That no section is read from the work tree, and a file planted at `dev/.cairn/local-env.json` or in the checkout is never read.
- The credential shapes: the check runs at write time, since a tree scan never sees this file; a token-shaped string is rejected.
- `settings` injecting a variable into a child: only listed names, only validated values.
- Folders: the reader never creates or deletes.
- The writer's atomic replace against a linked or hard-linked target.

## Scope check

Same as the proposal. Readings the plan makes, for the reviewer to confirm: (a) the record's `settings` list is the `CAIRN_*` names read by the graph today, fixed in code; (b) the proposal's "a helper that records an entry" is a `session.py environment set` subcommand, not a lifecycle step; (c) "install questions" are asked by the agent in chat after install, as the proposal's section 2 says, not by the installer; (d) the graph's use of the record, and the fingerprint rule, belong to the graph plan, with step 9 here as the joint check.

## Shown working

`tests/test_session_environment.py` (new) and the existing interpreter tests, unchanged:

- a fresh install in a temporary folder gives a record with only `interpreter`, and `environment check` lists every other entry as unsettled;
- a settled entry is returned by the reader and an unknown key or section is refused;
- a changed interpreter version is reported as drift, and an absent path as stale, with nothing repaired;
- a credential entry holding a planted token-shaped value (a long mixed-case string) is rejected at write time, and a variable name, a keychain pair and an absolute file path are accepted;
- a file planted at `dev/.cairn/local-env.json` or in the work tree is never read;
- a path tracked by Git, inside the project, or reached through a link is refused for `interpreters` and `compilers`, as the interpreter is today;
- the writer refuses a linked or non-regular target and never prints the whole record;
- `vm.py`'s launcher arm picks the recorded host only when none is marked.

**One check against a value the code did not compute** (the proposal's requirement): the recorded Python version equals what `python --version` prints when run from the recorded path, with the expected string written in the test, and a path that resolves through a link to a different version is refused. The existing `tests/test_session_interpreter.py`, `tests/security/test_git_interpreter_binding_portable.py` and `tests/test_skills_install.py` run unchanged; the graph tests and the full suite are not part of this plan, and Windows and Linux are not run.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../DOCUMENTATION_PLAN.md):
cross-cutting prescription → governing layer (`AGENTS.md`);
deliberation about what to build → deliberation layer (`dev/`);
description of the software as it is → descriptive layer (`docs/`). A
plan's *Scope* must name the doctrine-surface touched (or an explicit
"no doctrine surface").
<!-- cairn:end documentation-tier-home -->

Prose gates: `python tests/check_cairn.py` and `python dev/tools/link_check.py`. Not run by this plan's author: anything.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
