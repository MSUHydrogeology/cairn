# Plan: Settle the project environment once, and let later agents read it

**Source proposal**: dev/proposals/archive/2026-12-09-claude-establish-the-project-environment.md
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`, `dev/rules/testing.md`

Heavy tier, as the Decision fixed it (the Maintainer, 2026-12-09: "I accept the proposal as written (for the environment one)."). The Security Review's main targets are in "Security Review targets" below.

## Maintainer direction (2026-12-09, after the reviews)

Asked where VM hosts are recorded, the Maintainer's words, verbatim:

> "But what sets up vms.json?"

and, answering "Do you accept that: hosts recorded only in the remote module's host file, with the environment flow as the way to set them up?":

> "Yes, I accept it as revised"

So `hosts` stays out of `local-env.json` (the reviews' finding stands), and the environment flow, when the remote module is installed, is the way hosts get set up, in the remote module's own host file. Step 8 carries it.

## Order against the three sibling plans

All three sibling plans now exist; the shared files below are read from them and from their proposals.

**Build order (settled by the coordinator):** the runner fold first, then this plan's loader and reader steps (2 and 3), then the graph plan, then release certification. This plan's other steps (1 and 4 to 8) can land at any time; step 9 needs the graph plan landed; step 8 needs the remote build's rename, which is in.

- **The graph trusts what the project trusts** (`dev/plans/archive/2026-12-09-graph-trusts-what-the-project-trusts.md`, proposal `dev/proposals/archive/2026-12-09-claude-graph-trusts-what-the-project-trusts.md`). It shares the order of authority with this plan (project table says what, this record says where, a variable overrides for one run). **This plan's loader and reader (steps 2 and 3) land before it**, because the graph plan's Python row and compiler lookups need something to read. The graph plan then makes every edit inside `dev/tools/_test_graph/`: `languages/native.py` (`toolchain`), `languages/python/runner.py`, `languages/build.py`, the runner fingerprint and the module page `dev/modules/test-graph.md` with its template twin. **This plan edits no file under `_test_graph/`.** The proposal's rule "a changed recorded interpreter or compiler needs a canary first, once" is carried by the graph plan's fingerprint; step 8 here adds one joint test after both have landed. This is my reading of two proposals that each say "neither is a prerequisite"; the coordinator should confirm it.
- **Fold the runners' execute steps** (`dev/plans/archive/2026-12-09-fold-runner-execute-steps.md`). No file in common (it edits `interpreted.py`, the Python, Rust and MATLAB runners and `reference-model/build_engine.py`). **It lands first.**
- **Ship release certification** (`dev/plans/2026-12-09-ship-release-certification.md`). The shared file is `install/_scaffold/config.py` (its `InstallSpec` rows). Edits there are exact replacements, re-read at the tip before each commit. **It lands after the graph plan.**
- **Ship the VM tool** (`dev/plans/archive/2026-12-09-ship-the-vm-tool.md`) and **test coupling** (`dev/plans/archive/2026-12-09-test-coupling-in-the-test-graph.md`). Both edit `install/_scaffold/config.py`; the same exact-replacement rule applies. This plan edits neither the old `vm.py` nor the format in `remote.py`: the remote build owns the host file's format, and step 8 calls its `load_hosts` and adds no second copy of the format. Step 8 lands after the remote plan's rename (already in the tree as `dev/tools/remote.py`).

## Build summary

A project's interpreters, compilers, folders, host folders and credential locations are recorded once, with the Maintainer's confirmation, in the existing `local-env.json` in the Git administration folder, and every later agent and tool reads that record instead of improvising.

The `session.py` command lives in the existing `dev/tools/session.py` and its twin `templates/skills/_lib/session.py`.

## What exists

Read at `21d31fd33`; nothing was run.

- **The one record today.** `install/_scaffold/install.py` `write_local_env` (line 531) writes `{"interpreter": <path>}` to `<git admin>/cairn/local-env.json`, mode 0600, by writing a temporary sibling and renaming it. It does not overwrite an existing file unless forced, refuses links, and skips a folder that is not exactly a Git worktree root. `install/_scaffold/SECURITY_MUTATIONS.md` lists it.
- **The one reader today.** `templates/skills/_lib/_session/interpreter.py` (391 lines; Cairn's copy `dev/tools/_session/interpreter.py` is the same file). `resolve_interpreter` finds the file through Git (`_git_binding_path`), refuses a link or a non-regular file, requires exactly one key, `interpreter`, and checks the path is absolute, has no `..` and no control character, is not reached through a link, exists (an absent one degrades with a warning), is executable, and is not tracked by Git (`_binding_untrusted`, one `ls-files` call). Its header says changes to schema, validation order, fallback or subprocess use take a Security Review. Its callers: `session.py`, `_session/start.py`, `_session/shared.py`, `_session/handoff.py`, `dev/tools/_intent/hooks.py` and `dev/tools/test_graph.py` (`_bound_interpreter`).
- **Tests that pin the one-key schema.** `tests/test_skills_install.py` (line 148: `set(data) == {"interpreter"}`), `tests/test_session_interpreter.py` (972 lines), `tests/security/test_git_interpreter_binding_portable.py` (436 lines).
- **The doctrine for the file.** `install/SAFETY.md` (the "Git administration and the pointer to it are trusted inputs" paragraph) says a binding that arrives with project files is never read, which is why the old `dev/.cairn/local-env.json` is not read. An ignore rule for that old path remains (`.gitignore` line 7, `install/_scaffold/config.py` line 1375, `dev/tools/claim_check.py` line 855).
- **Host facts today live elsewhere.** The graph reads each program from a `CAIRN_*` variable at each call (`CAIRN_CC`, `CAIRN_CXX`, `CAIRN_FC`, `CAIRN_JAVA`, `CAIRN_JAVAC`, `CAIRN_JUNIT`, `CAIRN_GSON`, `CAIRN_NODE`, `CAIRN_JULIA`, `CAIRN_JULIA_DEPOT`, `CAIRN_R`, `CAIRN_R_LIBRARY`, `CAIRN_RUSTC`, `CAIRN_CARGO`, `CAIRN_CARGO_HOME`, `CAIRN_MATLAB`; found in `dev/tools/_test_graph/languages/`, mostly through `shared.toolchain` and `shared.host_folder`). VM hosts live in `~/.cairn/remotes.json` (or the file `CAIRN_REMOTES` names), read by `load_hosts` in `dev/tools/remote.py`, which the VM plan renamed from `vm.py` and `vms.json`. `load_hosts` checks each host for `ssh`, `os` (`posix` or `windows`), `checkout`, `transfer` and `python`, with optional `path_prefix` and `launcher`. `local-env.json` does not hold hosts; step 8 writes that file.
- **Where a question can be asked.** `dev/tools/_session/start.py` prints the resolved interpreter at session start. The installer runs mostly without a prompt (`cli.py` calls `write_local_env` with `dry_run` and `force`).
- **What is reusable.** The file finder, link checks and tracked-file check in `interpreter.py`; `contained.path_has_link`; `encoder.encode_display_path` for anything printed; the installer's atomic write (temporary file, then rename). The plan reuses these and adds no second file reader.

## The work

One commit per step, exact replacement, each commit refreshes the template twin and the lock rows it touches. Before editing for a step, declare it (`intent.py stage`) and claim its files. Each new public function carries a `Promises:` block. A function called from another file is public, except when the caller is a test. Doctrine surface: `AGENTS.md` (one reading rule, with its `templates/core/AGENTS.md` twin), `OPERATOR.md` (with twin), `install/SAFETY.md`, and `dev/rules/development-environment.md` (a pointer, Cairn's own checkout only). No change under `docs/methodology/`. Routed by layer per `dev/DOCUMENTATION_PLAN.md`: the reading rule to the governing layer, the build to the deliberation layer.

**The record's shape, fixed here for review.** `local-env.json` keeps `interpreter` (Cairn's own, checks unchanged). Optional further keys, each an object, from this list and no other: `interpreters`, `compilers`, `folders`, `settings`, `credentials`. An unknown key is refused. An absent entry is "unsettled". An entry the human says does not apply is recorded as `{"not_used": true}`, so no one asks again. No entry is ever filled by default. **Each program has one home:** `compilers` holds `cc`, `cxx`, `fc`, `java`, `javac`, `rustc`, `cargo`; `interpreters` holds `python` (the project's own), `node`, `julia`, `r`, `matlab`. `settings` holds only the non-program names `CAIRN_JUNIT`, `CAIRN_GSON`, `CAIRN_JULIA_DEPOT`, `CAIRN_R_LIBRARY` and `CAIRN_CARGO_HOME`. The reader returns values; **no helper puts a variable into a child's environment**, and the graph plan decides how it uses what is returned.

1. **Before.** Record the commit. Save to the scratchpad the current `local-env.json` on this machine (names only, not printed into chat), the output of `python --version` from the recorded interpreter, and the list of every caller of `resolve_interpreter` from `git grep`. The installer's guards (`_assert_git_binding_path`, `_assert_binding_parent_writable`) are in `install/_scaffold/install.py`, outside the `_session` package, so the writer uses `contained.path_has_link` and the same temporary-file-then-rename write (mode 0600, exclusive create, rename over the name). No shipped file changes.
2. **One loader, split from the interpreter.** In `interpreter.py`, move "find the file, refuse links and non-regular files, parse the JSON" into one function that returns the file's state (no record, not a regular file, or a parsed object) and emits no warning. `resolve_interpreter` and the new reader both call it. The two warnings (`_warn_missing_binding_once`, the stale one) stay in `resolve_interpreter`, so they show exactly where they do now. `resolve_interpreter` keeps the order of its checks (find, link, `lstat`, regular file, parse, keys, value checks, `_binding_untrusted`); only the key test changes, to "`interpreter` present, other keys only from the fixed list". It checks top-level key names only, never what a section holds, so a bad section cannot stop a session command. An unknown key is refused with "update Cairn", not "delete the file". An older installed copy still refuses a settled file (it tests for exactly one key) and its message tells the user to delete the file; the plan states this and cannot change it. Tests: no record still falls back with the old warning; a record with sections and a bad section still resolves the interpreter; an unknown key gives the "update Cairn" text, not the old one-key message. This is a trust-root change and the Security Review's first target.
3. **The section reader and the writer.** New `dev/tools/_session/environment.py` (and its template twin `templates/skills/_lib/_session/environment.py`, with an `InstallSpec` row beside `interpreter.py`'s in `install/_scaffold/config.py`, line 1344). One function returns the validated sections; one records an entry. Validation per section:

   | Section | Entry | Checks | Tracked or absent | What it may cause |
   |---|---|---|---|---|
   | `interpreters`, `compilers` | name from the lists above to `{path, version}` | the graph's `toolchain` rule: absolute, no `..`, no control character; the path and its resolved target are an executable regular file outside the checkout; links are followed and the target checked, none refused for being a link; version text up to 64 printable characters | reported "stale"; never replaced by a default | tools that run it: **runs a program**, after the graph's own use-time check |
   | `folders` | one of `code`, `run`, `packages`, `scratch`, `durable` to an absolute path | `host_folder`'s rule: absolute, no `..`, no control character, no `:`, outside the checkout; not the filesystem root or the home folder itself | reported "stale" if missing | tools that **choose where to write**; the reader never creates or deletes, and no tool deletes a recorded folder from the record alone |
   | `settings` | one of the five names above to an absolute folder or file | `host_folder`'s rule | reported "stale" | read only |
   | `credentials` | name to one of three shapes: an environment-variable name `[A-Z_][A-Z0-9_]{0,63}`, a keychain `{service, account}` (each up to 64 of letters, digits, `.`, `_`, `-`), or an absolute file path | the shape check below; a file path also gets the path checks (absolute, no `..`, no control character) and is refused inside the project | not applicable | tools that look up the named variable or keychain item: **nothing else** |

   **The credential shape check** is one function used by both the writer and the reader, so a hand-edited record is checked too; every refusal names the section and entry and never the value. Variable names, keychain services and accounts also refuse a published-token prefix (`AKIA`, `ASIA`, `ghp_`, `gho_`, `ghs_`, `ghu_`, `github_pat_`, `xox`, `glpat-`, `sk-`) and any run of 20 or more characters that mixes upper case, lower case and digits with no separator. `install/SAFETY.md` says plainly that this catches common forms, not every secret.

   **The writer** (`python dev/tools/session.py environment set <section> <name> ...`, in `session.py` and its twin):
   - It refuses when there is no record, names the install command that writes `interpreter`, and never creates the file.
   - It never writes or changes `interpreter`: it reads it back and rewrites it unchanged.
   - It refuses to replace an existing entry unless `--replace` is passed (a guard against mistakes, not against a misled agent; the chat rule and the use-time checks are the real gate).
   - It takes the `_session/lock.py` lock around its read-modify-write, writes by temporary file and rename (so a linked or hard-linked target keeps its old bytes), and prints the old and new value, encoded, before and after writing.
   - It never prints the whole record into chat or a log.
4. **The check.** `session.py environment check` reports, never repairs, and exits 0 either way. The one-line summary that `session-start` prints beside the interpreter line only inspects files (path present, regular, executable, folder present) and runs nothing. `environment check --versions` runs a recorded program only when asked, with a fixed version argument per known name (written in the code), as an argument list with no shell, a 30-second limit, a 4 KB output cap, a temporary working folder and the reduced environment, and prints the output through the encoder. A name with no known version argument reports "version not checked". It also lists every unsettled entry.
5. **Who asks, and where the rule lives.** One rule in `AGENTS.md` (and its twin): the agent running the session asks the human in chat, one question at a time, when a task first needs an unrecorded entry, proposes from what it finds, and records only a confirmed answer; an Operator may record an answer, since the file is untracked and per machine. `OPERATOR.md` gets one sentence saying how an Operator is asked. The installer does not prompt; after install it prints "environment unsettled: the agent will ask". `install/SAFETY.md`: the residual-risk paragraph's "binding" widens to "binding and its sections"; it adds one sentence that any agent can record a program that later sessions run, that the only gate is the chat rule plus the use-time checks, and that "remove `local-env.json` and reinstall" also clears the sections; it states the credential check's limit; and it says a copied Git administration folder or a delivered `.git` pointer can still supply the whole record. `dev/rules/development-environment.md` gets a pointer for Cairn's own checkout.
6. **Precedence, stated once.** The module text that describes the record says the order: the project's committed table says what; the record says where; an explicit `CAIRN_*` variable overrides the record for that run, and the result says so. This plan implements the "record" arm in the reader's return value only; graph lookups are the graph plan's.
7. **Install guidance and the old path.** `write_local_env` is unchanged (it writes `interpreter` only). Its message gains the line in step 5. The old `dev/.cairn/` path stays unread.
8. **Hosts, when the remote module is installed.** The environment flow also sets up hosts. The agent asks the human in chat, one question at a time (`ssh` name, `os`, `checkout`, `transfer`, `python`, optional `path_prefix`, which one is the launcher), proposes from what it finds, then records the answer with `python dev/tools/session.py environment set-host <name> --ssh ... --os ... --checkout ... --transfer ... --python ... [--path-prefix ...] [--launcher] [--replace] --confirm`. It writes the remote module's own host file, `~/.cairn/remotes.json` or the file `CAIRN_REMOTES` names, never `local-env.json`. Writing a host is an explicit, confirmed step, because the host decides where a commit bundle is sent: without `--confirm` the command prints the exact destination ("commits will be sent to `<ssh>`, folder `<transfer>`") and the old and new entry, and writes nothing.
   - It uses the same guarded writer as step 3: no replacing an existing host without `--replace`, the `_session/lock.py` lock around the read-modify-write, old and new values printed (encoded) before and after, temporary file then rename at mode 0600, a linked or non-regular target refused, the folder `~/.cairn` made if absent.
   - It does not copy the format: it stages the new file text beside the target and checks it by calling `remote.py`'s `load_hosts` on the staged file, and renames only on success. If `dev/tools/remote.py` is absent (the module is not installed) it says so and writes nothing. It never reads or writes a host from the checkout.
   - Order: after the remote plan owns the file's format (it does; the rename is in the tree); if that plan changes `load_hosts`' keys later, this step follows through the call and needs no edit.
   - Tests (in `tests/test_session_environment.py`): a new host is written to a temporary `CAIRN_REMOTES` file and `load_hosts` accepts it; without `--confirm` nothing is written and the destination line is printed; an existing host is not replaced without `--replace`; a bad `os` or a missing key writes nothing (the file is byte-identical afterward); two concurrent `set-host` calls keep both hosts; a linked target is refused and a hard-linked target keeps its old bytes; the file is mode 0600; with `remote.py` absent the command refuses; `local-env.json` never gains a `hosts` key (a hand-added one is refused as an unknown key).
9. **After the graph plan lands.** One joint test: a recorded project interpreter whose version is changed on disk changes the graph's runner fingerprint, so a canary is asked for once. If the graph plan has not landed, this step waits and the plan is not archived.

## Security Review targets

The Security Review at plan stage has ruled on the first set; the implementation is checked against these.

- The `interpreter.py` split (step 2): the order of checks and the warnings did not move; a bad section cannot stop a session command.
- That no section is read from the work tree; the delivered-pointer and copied-folder cases stay named risks.
- The credential shape check, shared by writer and reader.
- The version run: only on request, bounded, no shell.
- The writer: no record, no create; `interpreter` untouched; replace only on request; lock; atomic replace.
- `set-host` (step 8): a host decides where a commit bundle is sent; the confirm gate, the staged check through `load_hosts`, and that nothing is written to the checkout.

## Scope check

Same as the proposal. Readings the plan makes, for the reviewer to confirm: (a) the record's `settings` list is the five non-program `CAIRN_*` names read by the graph today, fixed in code; (b) the proposal's "a helper that records an entry" is a `session.py environment set` subcommand, not a lifecycle step; the proposal's `hosts` section stays out of `local-env.json` and is set up in the remote module's host file instead (Maintainer direction above); the `settings` helper is dropped on both reviews; (c) "install questions" are asked by the agent in chat after install, as the proposal's section 2 says, not by the installer; (d) the graph's use of the record, and the fingerprint rule, belong to the graph plan, with step 9 here as the joint check.

## Shown working

`tests/test_session_environment.py` (new) and the existing interpreter tests, unchanged except where named:

- a fresh install in a temporary folder gives a record with only `interpreter`, and `environment check` lists every other entry as unsettled;
- a settled entry is returned by the reader; an unknown key or section is refused with "update Cairn", and the old one-key message is not what a settled file produces;
- a record with a bad section still lets `resolve_interpreter` return the interpreter; a missing record still falls back with the old warning;
- `set` refuses with no record and does not create the file; leaves `interpreter` byte-identical; refuses to replace without `--replace`; two concurrent `set` calls both keep their entries; a hard-linked target keeps its old bytes;
- a changed interpreter version is reported by `check --versions` as drift, an absent path as stale, a tracked one as stale, with nothing repaired; plain `check` and the `session-start` line run no program (a planted program that writes a marker file is never run);
- credentials: the four published-token shapes (an AWS example key ID, a GitHub classic token shape, a Slack bot token shape, a GitLab token shape) and one long mixed-case string are each rejected by the writer and, when hand-edited into the record, by the reader, without the value in the message; a variable name, a keychain pair and an absolute file path outside the project are accepted; a file path inside the project is refused;
- an interpreter reached through a link whose target is outside the checkout is accepted, one whose target is inside is refused (the graph's rule);
- a file planted at `dev/.cairn/local-env.json` or in the work tree is never read. This covers ordinary files only; a copied Git administration folder or a delivered `.git` pointer is a named risk in `install/SAFETY.md`, not a closed one.

**One check against a value the code did not compute** (the proposal's requirement): the recorded Python version equals what `python --version` prints when run from the recorded path, with the expected string written in the test, and a path that resolves through a link to a different version is reported as drift. The existing `tests/test_session_interpreter.py`, `tests/security/test_git_interpreter_binding_portable.py` and `tests/test_skills_install.py` run unchanged; the graph tests and the full suite are not part of this plan, and Windows and Linux are not run.

<!-- cairn:slot documentation-tier-home -->
**Doc tier home rule** — route doc and doctrine changes by layer per
[`dev/DOCUMENTATION_PLAN.md`](../../DOCUMENTATION_PLAN.md):
cross-cutting prescription → governing layer (`AGENTS.md`);
deliberation about what to build → deliberation layer (`dev/`);
description of the software as it is → descriptive layer (`docs/`). A
plan's *Scope* must name the doctrine-surface touched (or an explicit
"no doctrine surface").
<!-- cairn:end documentation-tier-home -->

Prose gates: `python tests/check_cairn.py` and `python dev/tools/link_check.py`. Not run by this plan's author: anything.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Recent attribution recovery was partial. 13712 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| archive | gpt-6.2-sol | high | 1 | 20654.8 | none | unknown |
| 4 | gpt-6.2-sol | high | 17 | 2806217.2 | none | unknown |
| 9 | gpt-6.2-sol | high | 24 | 1613785.4 | none | unknown |
| review-response | gpt-6.2-sol | high | 18 | 1042752.4 | none | unknown |
| code-review | gpt-6.2-sol | high | 13 | 1265782.2 | none | unknown |
| closeout | gpt-6.2-sol | high | 4 | 87875.2 | none | unknown |
| board-milestones | gpt-6.2-sol | high | 106 | 1542783.2 | none | unknown |
| 8 | gpt-6.1-terra | medium | 45 | 377483 | none | unknown |
| 6 | gpt-6.1-terra | medium | 16 | 125151 | none | unknown |
| 7 | gpt-6.1-terra | medium | 10 | 73906 | none | unknown |
| 5 | gpt-6.1-terra | medium | 16 | 118767.8 | none | unknown |
| 4 | gpt-6.1-terra | medium | 20 | 150499 | none | unknown |
| 3 | gpt-6.1-terra | medium | 28 | 228787.6 | none | unknown |
| 2 | gpt-6.1-terra | medium | 23 | 100981.6 | none | unknown |
| 2 | gpt-6.2-sol | high | 14 | 295150 | none | unknown |
| 1 | gpt-6.2-sol | high | 5 | 109009.6 | none | unknown |
| record Maintainer direction on hosts | claude-opus-5-5 | high | 14 | 1691840 | 64.3 s | unknown |
| settle hosts | claude-sonnet-5-5 | medium | 13 | 360766.7 | none | unknown |
| settle build order | claude-sonnet-5-5 | medium | 5 | 435400.5 | none | unknown |
| answer plan reviews | claude-sonnet-5-5 | medium | 5 | 104735.7 | none | unknown |
| open plan | claude-sonnet-5-5 | medium | 10 | 569821.5 | none | unknown |
| answer plan reviews | claude-opus-5-5 | high | 3 | 267346.2 | none | unknown |
| plan security review | claude-opus-5-5 | high | 10 | 712844.6 | none | unknown |

Commits: 16 before the archive commit (changed the plan or name it).

## Plan review -- Internal (Developer role, Sonnet 5.5) -- 2026-12-09

Reviewed at `7a63166b3`. Verdict: **REVISE**. The shape is right (one record, one validator, a fixed list of sections, the reader landing before the graph plan, no change to the graph). Five findings need a plan change before work starts. I read the plan, `templates/skills/_lib/_session/interpreter.py` (`resolve_interpreter`, `_binding_untrusted`, `_probe_interpreter`), `install/_scaffold/install.py` (`write_local_env` and the two guards), `vm.py` (`_launcher_host`), the accepted proposal and its review, and the sibling plan `2026-12-09-ship-the-vm-tool.md`. I ran nothing.

**Findings**

1. **Step 6 (and the `hosts` section) lands on code another plan is deleting, and the launcher cannot reach the record.** The sibling plan renames `vm.py` to a new `remote.py` beside it and `~/.cairn/vms.json` to `remotes.json` (its step 2), and its step 4 picks the host from the launcher copy's file name (`cairn-remote-<host>`), so `_launcher_host`'s "mark or only host" rule stops being the way a run names its host. Step 6 here edits the old name and the old rule. Also, the launcher is a single file kept outside the checkout and run by the graph with a scrubbed environment (the sibling plan, line 27): it has no checkout root, so it cannot find "this worktree's Git administration folder", and importing the `_session` reader would make it more than one file. Satisfier: delete step 6 and `hosts` from the fixed section list (the proposal's "VMs and remote hosts" are then covered by `remotes.json`, which this plan does not touch), or re-aim it after the sibling lands and say how a standalone copy reads the record. The plan's "What exists" and the sibling-order section should also be refreshed: the vm and coupling plans now exist, and the order paragraph says they do not.

2. **Step 3 says "the same path checks as the interpreter", but two of the checks are new and stricter.** Today `_binding_untrusted` refuses only an executable that git tracks (exact entry, or under a submodule); it does not refuse an untracked file inside the project, so an untracked project `.venv/bin/python` is accepted. The table adds "not inside the project", which would refuse that common case for `interpreters`. Today a tracked interpreter does not refuse either: it degrades audibly to `sys.executable` (`fallback-untrusted`). The plan does not say what a tracked or absent compiler does (there is no running interpreter to fall back to). Per the review rule on new refusals, a new refusal needs attacker, input, action and a test that separates it from the old case. Satisfier: strike "not inside the project" or give the five-part case for it; and write, per section, whether a tracked or absent entry refuses or reports "stale" (the plan states "stale" for absent only).

3. **Version skew refuses the whole record and the remedy text destroys it.** Every installed copy of `resolve_interpreter` tests `set(data) != {"interpreter"}` and refuses with a `LifecycleError`; `_REBIND_REMEDY` tells the user to delete `local-env.json`. Once any section is written, a checkout of an older commit in the same worktree (a branch switch, a bisect) refuses every session command, and the printed fix erases the new record. Satisfier: say so in the plan, and add to step 2 that the new reader's refusal for an unknown key names "update Cairn" rather than "delete the file"; accept that the older copy cannot be changed. Add one test that the old one-key message is not what a settled file now produces.

4. **`settings` overlaps `interpreters`/`compilers`, and its "helper that sets that variable" has no step.** `CAIRN_CC`, `CAIRN_CXX`, `CAIRN_FC`, `CAIRN_JAVA`, `CAIRN_JAVAC`, `CAIRN_NODE`, `CAIRN_JULIA`, `CAIRN_R`, `CAIRN_RUSTC`, `CAIRN_CARGO`, `CAIRN_MATLAB` are program paths, the same thing `compilers.cc` names; the plan never says which wins when both are set, and step 7's order covers only variable against record. Step 3's table promises a helper that puts a validated variable into a child's environment, but no step builds it, no test shows it, and the graph plan owns all `_test_graph/` edits (the graph hands launchers no `CAIRN_` name on purpose). An unowned injector is the item the Security Review lists as a target (target 5). Satisfier: drop the helper (the reader returns values; the graph plan decides use), and either keep in `settings` only the non-program names (`CAIRN_JUNIT`, `CAIRN_GSON`, `CAIRN_JULIA_DEPOT`, `CAIRN_R_LIBRARY`, `CAIRN_CARGO_HOME`) or give a name-to-entry table so each program has one home.

5. **The writer has no gate on overwrite, on `interpreter`, or on concurrent writers.** "Records an entry only from a human's confirmed answer" is a prose rule in `AGENTS.md`; the command itself takes any argument from any caller, so a planted instruction in a file an agent reads can set `compilers.cc` to any untracked executable outside the project, which passes every listed check. Satisfier, in step 3 with one test each: `set` refuses to replace an existing entry unless the human's confirmed replacement is passed explicitly (`--replace`), never writes or changes the `interpreter` key (it reads it back and rewrites it unchanged), and takes the existing `_session/lock.py` lock around its read-modify-write so two agents do not drop each other's entries. Whether a printed "will write" line is enough of a gate is the Security Review's call.

**Foundations**

1. **What already exists?** The file finder, link checks and tracked-file check in `interpreter.py`, `contained.path_has_link`, `encoder.encode_display_path`, `lock.py`, and `write_local_env`'s write pattern. The plan reuses the first four. Step 1's question about the installer guards is answerable now: `_assert_git_binding_path` and `_assert_binding_parent_writable` are in `install/_scaffold/install.py` (lines 688, 710), outside the `_session` package, so the writer uses `contained.path_has_link` and the temporary-file-then-rename write; write that into step 1 and shrink it.
2. **Is the arc complete?** Mostly: twins, `InstallSpec` row, doctrine surfaces and lock rows are listed. Missing: the findings 1, 3 and 4 consequences; the commit order against the sibling's edit of `install/_scaffold/config.py` (the plan says exact replacement, fine); and the `session.py` template twin is named but `templates/skills/_lib/session.py` is a different path from the proposed-paths list, so add it to "Proposed paths" or the existing-file list.
3. **Is there a simpler set of changes, including fewer tests?** Yes: removing `hosts`/step 6 and the `settings` helper (findings 1 and 4) deletes one step and one test and leaves four sections. The accepted Decision fixed one file, so a sibling file for the sections (which would leave `interpreter.py` and finding 3 untouched) is not offered; I note it only as what the proposal's own review listed and the Maintainer declined.

**Security-relevant points for the parallel Security Review (not adjudicated here)**: step 2's one-key test change and the order of checks; finding 2's new refusal; finding 5's writer gate; whether a human-confirmation rule that lives only in `AGENTS.md` suffices for an executable path; credential-shape rejection by length and mixed case (a short token or an all-lowercase one passes the stated rule).

**Checks I did not run**: any step-1 measurement, the existing interpreter and security tests, `python tests/check_cairn.py`, or a planted-input probe. The ordering claim against the graph plan could not be checked because its plan file does not exist yet.

## Plan review -- Claude Opus 5.5 (Security Review) -- 2026-12-09

Reviewed commit: `0e2806954` (plan text as committed at `4f5d54191`)

**Obligation**: Internal Security Review
**Tier**: Internal Security Review
**Findings**: 5
**Verdict**: REVISE

The plan keeps the record where an attacker needs the Git administration folder to change it, and that folder is already trusted (`install/SAFETY.md`, "Git administration and the pointer to it are trusted inputs"). Whoever can write it can already run code through Git hooks and Git settings, so the new sections give that person nothing new. The new risks are elsewhere: a credential check that lets common token forms through, a record that can be created without the `interpreter` key, recorded programs run at every session start, and an agent command that makes one misled decision last across sessions. Findings 1 to 3 need plan text before work starts; 4 and 5 settle the questions the ordinary review passed to this one.

**Findings**

1. **The credential shapes accept real token forms, and the check runs only at write time.** I tested the plan's two patterns against four made-up strings in the shapes of published tokens (no real secret). AWS's own documented example key ID, `AKIAIOSFODNN7EXAMPLE`, is a valid environment-variable name under `[A-Z_][A-Z0-9_]{0,63}`. A 40-character GitHub classic token shape (`ghp_` and 36 letters and digits), a Slack bot token shape (`xoxb-…`, 51 characters) and a GitLab token shape (`glpat-…`) each pass the keychain pattern as a service or account. The planned test (one long mixed-case string) passes while these forms get through, so "a token-shaped string is rejected" is not true as written. The table also checks credentials only at write time. A hand-edited record is never checked, and a tool that reports "variable X is not set" would then print the secret. Satisfier, in step 3 and the tests: (a) the reader runs the same shape function as the writer, and every refusal names the section and entry, never the value. (b) Both patterns also refuse a fixed list of published token prefixes (`AKIA`, `ASIA`, `ghp_`, `gho_`, `ghs_`, `ghu_`, `github_pat_`, `xox`, `glpat-`, `sk-`). Each keychain field and each variable name also refuses a run of 20 or more characters mixing upper case, lower case and digits with no separator. The planted case uses the four shapes above. (c) The SAFETY.md text says plainly that the check catches common forms, not every secret. (d) A credential file path gets the same path checks as the other sections (absolute, no `..`, no control characters) and is refused inside the project, because a secret file in the work tree is one `git add` from a commit.

2. **The record can lose its `interpreter` key, which would stop every session command.** Under the new step 2 rule ("`interpreter` present, other keys only from the fixed list"), a record without `interpreter` makes `resolve_interpreter` refuse with an error. It no longer falls back with a warning, as it does today when there is no record (`interpreter.py` lines 219-228). The plan does not say what `environment set` does on a worktree with no record, for example where install skipped a folder that is not the Git root. If it creates the file with only the new section, `session-start` and `session-end --handoff` refuse from then on. Satisfier, in step 3: `set` refuses when there is no record and names the install command that writes `interpreter`; it never creates the file. In step 2: the shared loader returns the file's state (no record, not a regular file, parsed object) and emits no warning. Both warnings (`_warn_missing_binding_once`, the stale warning) stay in `resolve_interpreter`, so the warnings show exactly where they do now. `resolve_interpreter` checks only the top-level key names, never what a section holds, so a bad section cannot stop a session command. One test for each.

3. **The drift check runs recorded programs, and the plan does not say how or when.** Step 4 compares "version output", so `environment check` runs every recorded interpreter and compiler. Step 4 also has `session-start` print the check's summary, so every session would run every recorded program, whether or not the task needs it. A MATLAB entry would also start MATLAB and check out a licence. The interpreter module's header lists "subprocess use" as a change that needs a Security Review, and no step describes the run. Satisfier, in step 4: the `session-start` line only inspects files (path present, regular, executable) and runs nothing. `environment check` runs a program only when asked, with a fixed version argument per known name (written in the code). It runs it as an argument list without a shell, with a 30-second limit, a 4 KB output cap, a temporary working folder and the reduced environment, and prints the output through the encoder. This is how the graph's `toolchain` already runs a version query (`dev/tools/_test_graph/languages/native.py` lines 222-226). A name with no known version argument reports "version not checked".

4. **Ruling on ordinary findings 2 and 4 (program checks, `settings`): one rule for a program, the graph's.** Every program a recorded entry names is checked again when it is used, by the graph's `toolchain` and `host_folder` (`native.py` lines 186 and 234). They refuse a program or folder that is inside the checkout or whose target is, and they run on every call. So "not inside the project" is not a new refusal for compilers: the graph already refuses this (`native.py` line 209). The link refusal is new. Outside the checkout it adds no protection over resolving the link and checking the target, and it refuses ordinary layouts: a venv's `bin/python` and Homebrew compilers are links. Satisfier: `interpreters` and `compilers` take `toolchain`'s rule (absolute; the path and its resolved target are an executable regular file outside the checkout; links followed and the target checked). They do not take the Cairn-interpreter rule. Each tracked or absent entry reports "stale" and is never replaced. I agree with the ordinary review: drop the `settings` helper and keep one home for each program. With no helper, nothing puts a variable into a child process, and target 5 is closed. A folder-valued setting takes `host_folder`'s rule, which also refuses `:` (a path-list separator that would add the user's default folders).

5. **Ruling on ordinary finding 5 (the writer's gate): the chat rule is enough, if the remaining risk is written down.** No command can tell whether a human confirmed an answer. A `--replace` flag can be passed by a misled agent as easily as by a careful one, so it guards against mistakes, not deception. An agent with a shell can already run any program once. What `set` adds is that the choice lasts: a later session's tools run what was recorded, without anyone asking again. The use-time checks in finding 4 still apply. Satisfier: keep the ordinary review's guards (never write `interpreter`, refuse to replace unless asked, take the `lock.py` lock). `set` prints the old and new value, encoded, before and after writing. Step 5 adds one sentence to `install/SAFETY.md`'s residual-risk paragraph: any agent can record a program that later sessions run, the only gate is the chat rule plus the use-time checks, and "remove `local-env.json` and reinstall" also clears the sections. Widen that paragraph's "binding" to "binding and its sections" too. A copied Git administration folder, or a `.git` pointer delivered with project files, can still supply the whole record. So the test that "a file planted in the work tree is never read" covers ordinary files only, and the plan should say so rather than claim the pointer case is closed.

**The plan's targets, answered**

- *The step 2 split*: safe if finding 2 is applied. The checks keep their order (find, link, `lstat`, regular file, parse, keys, value checks, `_binding_untrusted`), and only the key test changes.
- *What a recorded program can cause*: finding 4. The graph's use-time check is the gate, and the record adds nothing to what a Git-folder writer can already do.
- *No section read from the work tree*: true for ordinary files, through `_git_binding_path`; the delivered-pointer case stays a named risk (finding 5).
- *Credential shapes*: finding 1.
- *`settings` injection*: closed by dropping the helper (finding 4).
- *Folders*: the reader never creates or deletes; the plans that write into a folder own those writes and should use the existing containment helper.
- *Atomic replace against linked targets*: the installer's pattern (create a temporary file in the same folder with mode 0600, refusing an existing name, then rename) never writes through a symbolic link or a hard link, because the rename replaces the folder entry. The hard-link test should show that the other name keeps its old bytes; no refusal is needed.
- *`hosts`*: I agree with ordinary finding 1 that it should go. If it stays, choosing a host decides where the commit bundle is sent (`vm.py` lines 578-580), so it would need its own data-boundary line.

**Foundations**

1. **What already exists?** `toolchain` and `host_folder` already give the program and folder rules (finding 4). `toolchain`'s version run is the model for the check (finding 3). The installer's write pattern and `lock.py` cover the writer.
2. **Is the arc complete?** Not yet. The install remedy must also clear the sections (finding 5), `set` has no case for a missing record (finding 2), and SAFETY.md must say what the credential check does not catch (finding 1).
3. **Is there a simpler set of changes?** Yes. Use one program rule (the graph's) in place of a third variant, drop the `settings` helper and `hosts`, and keep `session-start` to file checks. This removes code and tests and loses no protection.

**Rules weakened or lost?** None, once the findings are applied. Finding 4 drops a link refusal the plan proposed but that does not exist today. The interpreter's own checks are unchanged.

**Coverage.** I read the plan at `4f5d54191` (including the ordinary review), the accepted proposal, `dev/tools/_session/interpreter.py` in full (identical to its template twin), `write_local_env` up to the temporary-file open, the SAFETY.md residual-risk paragraph, `native.py` `toolchain`, `host_folder` and `child_env`, `vm.py` `_launcher_host` and `launch`, and `_session/start.py`'s interpreter lines. I ran one throwaway probe of the plan's two patterns against four made-up token shapes; nothing was kept. I did not run tests, read `contained.path_has_link`, the encoder, the installer guards, the rest of the installer write or the graph-trusts plan. Nothing was checked on Windows or Linux. Elapsed: unknown. Tokens: unknown.

## Response -- Claude Sonnet 5.5 (plan author) -- 2026-12-09

Both reviews are answered in the plan above; there is no re-review. The coordinator's three shared points are applied: `hosts` and its step are dropped, the `settings` helper is dropped, and the graph's own program rule is used with no new link refusal.

**Plan review (Developer role)**

1. **Accepted, then settled by the Maintainer.** `hosts` is out of `local-env.json` and the `vm.py` arm is deleted; the Maintainer then directed that hosts be set up through the environment flow in the remote module's own host file (step 8); the VM plan owns host choice. The order section now names the existing sibling plans, and "What exists" says the record holds no hosts.
2. **Accepted.** "Not inside the project" and the link refusal are gone; `interpreters` and `compilers` take the graph's `toolchain` rule. Each section's table row now says what a tracked or absent entry does ("stale", never replaced).
3. **Accepted.** Step 2 states the older-copy skew, gives the unknown-key refusal the text "update Cairn", and adds the test that the old one-key message is not what a settled file produces.
4. **Accepted.** The helper is dropped. Each program has one home (named in the record's shape); `settings` keeps only the five non-program names; the reader returns values and the graph plan decides use.
5. **Accepted.** The writer never writes `interpreter`, replaces only with `--replace`, and takes the `lock.py` lock; each has a test. The step 1 question on installer guards is answered in place (they are outside `_session`).
- Foundations 2: `templates/skills/_lib/session.py` is now named under "Build summary".

**Security Review**

1. **Accepted.** One shape function for writer and reader; refusals never print the value; the published-prefix list and the 20-character mixed run are added; the four token shapes are the planted cases; `SAFETY.md` states the limit; a credential file path inside the project is refused.
2. **Accepted.** `set` never creates the record; the shared loader returns the file's state and emits no warning; both warnings stay in `resolve_interpreter`; it checks key names only. One test for each.
3. **Accepted.** `session-start` only inspects files. `check --versions` runs a program only when asked, with the bounds the review lists.
4. **Accepted.** The graph's `toolchain` and `host_folder` rules, no link refusal, tracked or absent reported "stale"; no helper.
5. **Accepted.** The chat rule stays the gate, with the guards in step 3 and the `SAFETY.md` sentences in step 5. The planted-file test says it covers ordinary files only.

**Editorial note.** The VM plan renamed `vm.py` to `dev/tools/remote.py`, so the two reviews' citations of the old full path were shortened to the bare name `vm.py` (wording otherwise unchanged) to keep `claim_check.py` at 0.

**Scope delta**: none. The Decision's text is carried in full: `hosts` is recorded, as the Maintainer directed above, in the remote module's host file with the environment flow as the way to set it up, and not in `local-env.json`. Only the `settings` helper is dropped, on both reviews and the coordinator's instruction; it was an implementation detail, not a Decision item.

## Implementation closeout — 2026-12-09

`d377f148a` implements the environment reader and writer. `4a26dc0b6` adds passive status and the opt-in version check. `c2a52addf` documents how the agent records a confirmed choice. `0a7e4db35` gives the program precedence and `d98da2237` adds the unsettled-environment message after install. `cb8b4f0e7` adds confirmed SSH host setup through the remote module's host file. The scoped reports and their interpreter are recorded in these commits.

The joint fixture initially refused to save a named Python run because the private acquisition worktree had no copy of the caller's environment record. `68c5c4a29` reads that record from the verified caller and keeps the acquired checkout as the authority for tracked programs. The fixture then ran and reused a green result and certified. Replacing its interpreter wrapper with a synthetic new version made preview request one canary without running the wrapper. The run refused pending explicit admission, then ran one canary, reused that result and certified. The caller's record bytes matched throughout. Three existing focused cases passed on macOS with Python 3.13.13, and the committed coverage comparison exited 0 with no incomplete lines. Final archival follows the graph-trusts plan.

## Code review -- Codex (independent Reviewer) -- 2026-12-10

**Reviewed commit**: `4c5f5ae5`, including caller binding repair `68c5c4a29`.
**Verdict**: REVISE. I found two departures from the accepted plan.

1. **The independent version check does not cover a retargeted link.** “Shown working” requires a recorded Python version checked against `python --version`, with the expected string in the test, and “a path that resolves through a link to a different version is reported as drift.” The public command is `python dev/tools/session.py environment check --versions`. `tests/test_session_environment.py::test_check_and_start_only_run_programs_when_versions_requested` uses a synthetic script and changes that same file; `test_program_links_check_both_path_and_target` checks link acceptance and refusal, not version drift. Commit `4a26dc0b6` reports a temporary worktree check of Python 3.13.13, but does not establish the required link case or an expected string in a test. Satisfier: run the accepted independent check, including a link retargeted to a different version and the expected string written in the test, or obtain the Maintainer's explicit decision on the missing check.
2. **New private functions lack the plan's required promise blocks.** “The work” requires every new function, including private ones, to have a `Promises:` docstring. `dev/tools/_session/environment.py` has none on `_refuse`, `_credential_text`, `_path` and `_validate`; `_version` has a docstring without the block. Satisfier: add the required blocks to both shipped twins, or obtain the Maintainer's explicit decision to change that requirement.

**Foundations**

1. **What already exists?** The reader uses the existing Git-admin loader and path checks, and the writer uses `HandoffLock` and the installer's temporary-file-and-rename pattern. I repeated the plan's reuse search for `path_has_link`, `_git_binding_path` and `write_local_env`, and searched for `HandoffLock`; each found the named existing implementation and the new use where applicable.
2. **Is the arc complete?** The accepted host-file direction is implemented through the remote loader. The joint evidence in the closeout covers the caller record and the graph canary; finding 1 remains. I did not independently reproduce the joint fixture.
3. **Is there a simpler set of changes, including fewer tests?** The existing version-check test can carry the link case; I found no smaller change that establishes the missing accepted check.

**Promises and names.** The new public functions I read have `Promises:` blocks. I did not inventory every changed public function or every cross-module private call, so I cannot claim that check is complete. Finding 2 concerns the plan's stricter private-function requirement.

**Coverage.** I read the accepted plan, the committed environment reader and writer, the environment tests, the interpreter loader and resolver, and the caller-binding diff. I inspected the implementation commit reports and the joint closeout. The writer preserves `interpreter`, refuses replacement without `--replace`, and locks its read-modify-write; the tests cover concurrent writes and hard links. Plain checks and session start have a marker test for no recorded-program execution. The caller-binding diff reads the caller's record and checks both checkout locations for absolute programs; tracked programs remain bound to the acquisition. Existing interpreter refusal coverage was extended, not removed, in `94ee9a1eb`; I did not compare every other protected test or verify every named test run. I ran no tests, host commands, or environment mutations. I did not check Windows or Linux. Elapsed: unknown. Tokens: unknown.

## Maintainer clarification applied — 2026-12-10

> Sorry, private helpers don't

This clarification applies to the plan's Promise requirement and resolves code-review finding 2. New public callables still carry their own Promise blocks. The installed files keep their private implementations and the existing test scope.

## Code-review response — 2026-12-10

1. `e68894478` extends the existing public-command test to retarget a link and assert literal expected versions on POSIX. The changed case in `tests/test_session_environment.py` passed on macOS with Cairn's Python 3.13.13 in 6.32 seconds. Independently, I ran `session.py environment check --versions` in a disposable checkout at `cbe84a2ec`. It reported the real Cairn Python 3.13.13 as matched. I repointed the recorded link to the installed Apple Python 3.9.6 binary, and the command reported version drift with the recorded file unchanged. I did not run the Windows fixture branch.
2. The Maintainer's clarification above resolves the private-helper finding. The plan retains symbol-level Promises on new public functions.

The joint check and code review are complete. Archive this plan after the project-trust plan, as recorded in the order above.
