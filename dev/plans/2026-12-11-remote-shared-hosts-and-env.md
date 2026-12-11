# Plan: Remote shared host files, per-host environment, Git readiness, and Windows names in the graph (#122)

**Source proposal**: [dev/proposals/archive/2026-12-11-claude-remote-shared-hosts-and-env.md](../proposals/archive/2026-12-11-claude-remote-shared-hosts-and-env.md) (#122), accepted at heavy tier with both Revisions and no further proposal review (Maintainer, 2026-12-11)
**Status**: ready-to-implement
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (shipped Python templates are high-risk); `dev/agent_collaboration.md` > "Review rules" (naming the attacker for each new refusal), "Working tree and commits", "Verification" and "Cairn Plain Language" rule 12; `dev/rules/testing.md`

## Build summary

Let a host entry in `remote.py`'s host file set environment variables and a list of `PATH` folders, document how several projects share one host file, make `check` say whether Git can commit on the host, and make the graph's `child_env` keep `SystemRoot` on Windows.

Proposed paths:
- `tests/test_remote_env_check.py` (made only in a disposable clone in Step 3; never committed here)

The work lands as two commits. Commit 1 is parts 1 to 3 of the proposal, all in the remote module. Commit 2 is part 4, in the test graph. After both, one step of direct checks runs on Cairn's two hosts, and the results go into this plan. Every outcome the proposal accepted is kept; nothing is cut.

Terms used below:
- The **host file** is `~/.cairn/remotes.json`, one entry per host. Graph launchers always read it; a direct `remote.py` command reads `CAIRN_REMOTES` instead when that is set.
- A **launcher copy** is a copy of `remote.py` kept outside the checkout and named `cairn-remote-<host>`. The graph runs it to run the graph on that host.
- **LHM** and **modflow_tools** are adopter projects on Cairn. LHM posted the patch this plan takes, in [#122](https://github.com/MSUHydrogeology/cairn/issues/122).
- A **Git identity** is the name and email Git writes on a commit, for the author and for the committer.

## What exists

I read these at `afdae7d7a`. Line numbers are from the template copies. I ran nothing on a remote host.

**The remote tool.** `templates/modules/team-gated/remote.py` is the source; `dev/tools/remote.py` is byte-identical (`cmp`, no output).
- `load_hosts` (line 100) reads the whole file and checks every entry; any bad entry raises `ValueError`, so one entry stops every command. Its last check is `os` (lines 127 to 128). It ignores unknown keys, such as the `workers` key on this machine's file.
- `remote_command` (line 138) builds the one string each command sends. On POSIX it is `cd '<checkout>' && <words>`. On Windows it is `cd /d "<checkout>" && set "PATH=<path_prefix>;%PATH%" && <words>`, the `set` only when `path_prefix` is truthy. POSIX ignores `path_prefix`. Every command goes through it: `sync`'s steps, `run` and `launch` (both through `_run_here`), `check` and `clean`.
- `_check_here` (line 292) runs on the host from the checkout. It prints three lines ("Checkout commit", "Visible test processes", "Last graph run") and returns 0.
- `_run_here` (line 566) sets `TMPDIR`, `TEMP` and `TMP` to a private `mkdtemp` folder and drops four `CAIRN_` approval names; `launch_here` (line 499) copies that environment to the graph run, dropping only `CAIRN_REMOTE_` names.
- The module docstring's `run` promise (lines 49 to 53) says "on Windows the configured folder goes first on `PATH` for that command only". The `check` promise is lines 60 to 61.
- `session.py environment set-host --path-prefix` writes `path_prefix` as one string (`templates/skills/_lib/session.py` line 281) and checks the staged file with `remote.load_hosts` (`_session/environment.py` line 383).

**Where variables go after the host shell.** The graph's Python runner drops `PYTEST_ADDOPTS` and `PYTEST_PLUGINS` and rewrites `PYTHONPATH` (`languages/python/runner.py` lines 55 and 334). A release run drops every `PYTEST_` and `PYTHON` name, three `CAIRN_` names and the project's `release_env_drop`, all compared upper-cased (`core/release.py` lines 37 to 44). The graph's own Git reads use a fixed environment with no `GIT_` names from the user (`templates/skills/_lib/git_read.py` lines 515 to 526).

**The graph's native environment.** `templates/modules/default-on/_test_graph/languages/native.py` is the source of `dev/tools/_test_graph/languages/native.py` (byte-identical). `HOST_ENV` (line 59) has one mixed-case name, `SystemRoot`. `child_env` (line 337) keeps `key in HOST_ENV`, so on Windows, where Python upper-cases every name, `SYSTEMROOT` is dropped. `child_env` also builds the environment for the launcher (`core/launcher.py` lines 60 and 88), build and version probes and the interpreted rows. Two tests add names to `HOST_ENV` by monkeypatching it (`tests/test_interpreted_rows.py` lines 305 and 457), so the comparison must read `HOST_ENV` at call time.

**Docs.** `templates/modules/team-gated/remote.md` and `dev/modules/remote.md` are byte-identical, as are `templates/modules/default-on/test-graph.md` and `dev/modules/test-graph.md`. The remote page's launcher paragraph is line 22 and its scratch-folder paragraph line 28. The test-graph page's per-file scratch-folder sentence ends on line 238 ("...and save at the end."). Each installed copy has a row in `dev/.cairn/cairn-lock.yml`. The lock's base cache (`dev/.cairn/base/dev/modules/`) already differs from both pages and is not edited by hand.

**Tests.** `tests/test_remote_tool.py` guards `remote_command`, `load_hosts`, `main`, `clean`, `check` and `sync`. Its `test_posix_command_runs_in_the_checkout_with_the_configured_python_and_quotes_words` and `test_windows_command_changes_drive_puts_the_prefix_first_on_path_and_quotes_spaces` already pin today's command for a host without `env` (POSIX with no `path_prefix`, Windows with a string one). `test_check_reports_only_safe_fields` asserts `_check_here`'s exact lines through a mocked `subprocess.run`. `tests/test_native_runners.py` guards `native.py` whole.

### Planned symbols

No new public function or class. The new helpers are private to `remote.py`.

| Symbol | Job |
|---|---|
| `templates/modules/team-gated/remote.py::_check_settings` | New private helper: refuse one host's unsafe `env` or `path_prefix`, raising `ValueError` that names the host, the key and the rule. Called by `load_hosts` after the `os` check, because the separator depends on `os`. |
| `templates/modules/team-gated/remote.py::_git_identity` | New private helper: run `git var GIT_<kind>_IDENT` in the current folder with both streams captured and discarded, and return `ready`, `not resolvable (a commit on this host would fail)` or `unavailable`. |
| `templates/modules/team-gated/remote.py::load_hosts` | Modify existing entry: call `_check_settings` for each host. |
| `templates/modules/team-gated/remote.py::remote_command` | Modify existing entry: put the `env` and `path_prefix` steps between `cd` and the command, on both systems. |
| `templates/modules/team-gated/remote.py::_check_here` | Modify existing helper: print the two Git identity lines after "Last graph run"; exit stays 0. |
| `templates/modules/team-gated/remote.py::_git` | Modify existing helper: run the tool's own Git calls without any inherited `GIT_` name, as `git_read.py` does for the graph's Git reads (Security Review finding 1). |
| `templates/modules/default-on/_test_graph/languages/native.py::child_env` | Modify existing entry: compare upper-cased names on Windows, exact names elsewhere; gains a `Promises:` list. |

Four module constants in `remote.py` hold the rules: `_ENV_NAME` (the name pattern), `_ENV_REFUSED` (`PATH`, `TMPDIR`, `TEMP`, `TMP`), `_ENV_DROPPED` (the prefixes `PYTEST_`, `PYTHON`, `CAIRN_`) and `_UNSAFE` (the pattern `["%\x00-\x1f\x7f]`, LHM's).

Reuse weighed: the `env` setup stays inline in `remote_command`, as in LHM's patch, rather than a third helper. `remote.py` cannot import the graph's name filters: a launcher copy "needs nothing beside it" and its SHA-256 is its identity. The shared name-matching helper the fourth #122 comment suggested is not built (Revision 2 gives the reasons; the Decision kept that choice).

**`code_map.py --planned` leads.** `python3 -I dev/tools/code_map.py --planned` on this plan exited 0 (19,237 symbols scanned, no diagnostics). For `_check_settings` the top lead is `load_hosts` itself, its caller; the rest (`rust/runner.py::check_sources`, `launcher.resolve`, `interpreter.load_local_env`) check other inputs. For `_git_identity` the leads are `remote.py`'s `launch_here`, `identity` and `launch` and unrelated graph code; none runs `git var` or reports a Git identity.

## The work

Edit the template copy of each file, then copy it byte for byte to its `dev/tools/` or `dev/modules/` install. Every prose edit is an exact replacement; nothing is rewrapped. Before each commit, run `python dev/tools/intent.py list` as its own command: the #121 messages work and the #120 plan also edit `remote.py` (in `sync` and `check`, not the functions below), and another session held a claim on `dev/.cairn/cairn-lock.yml` when this plan was written. Serialize with any open claim. The order with #120 and #121 only decides who rebases.

### Commit 1: the remote module (parts 1 to 3)

1. **`load_hosts` and `_check_settings(name, host)`.** After the `os` check, `load_hosts` calls `_check_settings`. All name checks compare upper-cased names, on every system (Response point 6). In this order:
   - `env` absent: nothing to check. Otherwise it must be an object whose names are text that `re.fullmatch` accepts against `[A-Za-z_][A-Za-z0-9_]*` and whose values are text. It must be `re.fullmatch`: `remote_command` writes the name unquoted, so a looser match such as `re.match` would let `A;B` or `A\nB` reach the shell (plan review finding 1). Else: "host '<name>': env must be an object from variable names to text values; fix the host file."
   - A name whose upper-cased form is `PATH`: "host '<name>': env cannot set 'Path'; list the folders in path_prefix instead."
   - `TMPDIR`, `TEMP` or `TMP`: "host '<name>': env cannot set 'tmp', because each remote run sets TMPDIR, TEMP and TMP to its own private folder; remove it from the host file."
   - A name starting with `PYTEST_`, `PYTHON` or `CAIRN_`: "host '<name>': env cannot set 'PYTEST_ADDOPTS', because the graph drops or sets PYTEST_, PYTHON and CAIRN_ names itself, so the value would be ignored or would change what a run checks; remove it from the host file."
   - A value that is empty or matches `_UNSAFE`: "host '<name>': env value for '<var>' is empty or holds a double quote, a percent sign or a control character, which the Windows command line cannot carry; change the value."
   - `path_prefix` absent, `null` or a string: nothing to check. A string is used whole, as today; an empty string is ignored.
   - `path_prefix` a list: each entry must be nonempty text, must not match `_UNSAFE`, and must not hold the host's path-list separator (`:` for `posix`, `;` for `windows`). Else: "host '<name>': path_prefix entry <n> is empty or holds a double quote, a percent sign, a control character or the path-list separator '<sep>'; give one folder per entry." An empty list adds nothing.
   - `path_prefix` of any other type (number, `true`, object): "host '<name>': path_prefix must be a folder or a list of folders." See the Scope check: this is the one refusal on an existing key.

   The `load_hosts` docstring becomes "Read and check the host file; raise ValueError with a plain reason. One bad entry refuses the whole file."
2. **`remote_command`.** The words are built as today. Then the setup steps, each followed by ` && `, go between `cd` and the command: one per `env` entry in file order, then `PATH` when `path_prefix` is a nonempty string or a nonempty list.
   - POSIX (WSL included): `export NAME=<shlex.quote(value)>`, then `export PATH=<shlex.quote(prefix)>:"$PATH"`, where `prefix` is the string whole or the list joined with `:`.
   - Windows: `set "NAME=value"`, then `set "PATH=<prefix>;%PATH%"`, where `prefix` is the string whole (today's form) or the list joined with `;`.
   - A host with neither key gets exactly today's string, byte for byte. A Windows host with only a string `path_prefix` gets today's string too.

   The name is not quoted: `_check_settings` already limits it to letters, digits and underscores.
3. **`_git_identity(kind)` and `_check_here`.** `_git_identity` runs `["git", "var", f"GIT_{kind}_IDENT"]` with `capture_output=True`, `timeout=10` and `check=False`, and never prints what it captured. Exit 0 gives `ready`; any other exit gives `not resolvable (a commit on this host would fail)`; `OSError` or `SubprocessError` gives `unavailable`. `_check_here` prints `Git author identity: <word>` and `Git committer identity: <word>` after "Last graph run" and still returns 0. Git's refusal text names the account and machine, so it is discarded with the rest.
4. **`_git`** (Security Review finding 1). `_git` passes `env={key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}` to `subprocess.run`. Today a `GIT_WORK_TREE`, `GIT_DIR` or `GIT_INDEX_FILE` from the host's shell, and after this plan from `env`, takes effect ahead of `-C` and can make `_unchanged` report a changed private worktree as unchanged. `_git` is used only by `remote.py`'s own Git calls: `launch_here`'s fetch, worktree add and remove, `_unchanged`, and the local `_bundle`. The command under test still gets the full environment, and `sync`, `clean` and `check` still run Git through `remote_command` with the host's names, so `GIT_AUTHOR_*` and `GIT_COMMITTER_*` keep working there. This follows `git_read.py`, which already runs the graph's own Git reads with a fixed environment. It refuses nothing.
5. **Module docstring** (both copies), by exact replacement.
   - After the launcher-mark sentence (lines 18 to 19), add: "Several projects on one machine share ``~/.cairn/remotes.json``: give each project its own host entries, such as ``lhm-linux``, and use only copies named ``cairn-remote-<host>``. Mark no host there with ``"launcher": true``, because a mark makes every other project's copy refuse. The file is checked as a whole."
   - Add ``"env": {"GDAL_DATA": "/home/user/miniconda3/envs/project/share/gdal"}`` to the `linux` example entry.
   - The `run` promise's "on Windows the configured folder goes first on ``PATH`` for that command only." becomes: "every command the tool sends to a host first sets that host's ``env`` variables and puts its ``path_prefix`` folders (one folder, used whole, or a list) first on ``PATH``, on POSIX and Windows hosts, for that command only. The host file is refused before any command is built when ``env`` is not an object of names to text, names ``PATH``, ``TMPDIR``, ``TEMP``, ``TMP`` or a name starting ``PYTEST_``, ``PYTHON`` or ``CAIRN_`` in any letter case, or holds an empty value or one with ``"``, ``%`` or a control character; or when a list ``path_prefix`` entry is empty, holds those characters or the host's path-list separator."
   - The `run COMMIT -- ARGUMENT ...` promise's "in a private worktree whose ``HEAD`` equals COMMIT with no change before and after;" becomes "in a private worktree whose ``HEAD`` equals COMMIT with no change before and after, checked by Git calls that ignore inherited ``GIT_`` names;".
   - The `check` promise becomes: "``check`` reports the checkout commit, visible test process count, last graph-run summary, and whether Git can resolve an author and a committer identity there, never displaying either, without changing the host. It never displays process arguments, and a missing identity does not change its exit status."
6. **Module page** (`templates/modules/team-gated/remote.md`, then `dev/modules/remote.md` byte for byte).
   - After the scratch-folder paragraph (line 28), add the Revision's sentence as its own paragraph:
     > A run's scratch folder and the graph's copy of the source are readable only by the account that started the run. A test that runs part of itself as another account must give that account readable copies of its own inputs; otherwise that account may import an installed copy of the package instead, with no error.
   - At the end of the page, add three sections:
     > ## Several projects on one machine
     >
     > Graph launchers do not see `CAIRN_REMOTES` and always read `~/.cairn/remotes.json`, so several projects on one machine share that file, and the host name is each project's only route to its own host.
     >
     > - Give each project its own host entries, named with a project prefix such as `lhm-linux`, each with its own `checkout`.
     > - Give each project its own launcher copies, such as `cairn-remote-lhm-linux`, and list them in that project's `[tool.test_graph] launchers`. For direct use, run `sync lhm-linux` or `run lhm-linux`.
     > - In a shared file, use only launcher copies named for one host (`cairn-remote-<host>`). The plain `cairn-remote` needs a single host or one marked host, so it cannot be used, and a `"launcher": true` mark stops every other project's launcher. Mark no host in a shared file.
     > - The file is checked as a whole. One project's bad entry, such as a refused `env` name, stops every project's launchers and direct commands until it is fixed. The error names the host.
     >
     > ## Per-host environment
     >
     > A host entry may set environment variables with `env`, an object from variable name to text value, such as `"env": {"GDAL_DATA": "/home/user/env/share/gdal", "MKL_THREADING_LAYER": "SEQUENTIAL"}`. `path_prefix` puts folders first on `PATH`: one folder as a string, or a list of folders. Every command the tool sends to the host (`sync`, `run`, `check`, `clean` and a launcher's graph run) sets both after changing to the checkout, and stops if a step fails.
     >
     > - A string `path_prefix` is used whole, as before, so on Windows it may still hold `;` or `%USERPROFILE%`. It now also applies on POSIX hosts. An empty string is ignored.
     > - `env` reaches `run` and every graph run on the host, ordinary and release, except names the project lists in `release_env_drop`. It reaches native-language children (MATLAB, R, compiled code) only for names on the graph's short list of host variables, such as `LANG` and `MLM_LICENSE_FILE`.
     > - `GIT_` names reach every Git command that `sync`, `clean` and `check` run on the host, and the tests. A launcher run's own fetch, private worktree and clean-checkout check ignore them. Set only `GIT_AUTHOR_*` and `GIT_COMMITTER_*` there on purpose, for example to give a test-only host a commit identity.
     > - `env` refuses these names in any letter case, on every system: `PATH` (use `path_prefix`); `TMPDIR`, `TEMP` and `TMP`, which each run sets to its own private folder; and any name starting with `PYTEST_`, `PYTHON` or `CAIRN_`, which the graph drops or sets itself. A name uses only letters, digits and underscores and does not start with a digit.
     > - Each value, and each entry of a list `path_prefix`, must be nonempty and hold no `"`, `%` or control character, which the Windows command line cannot carry. The `"` and `%` rule applies on every host so that one shared file reads the same everywhere; it is needed only on Windows. A list entry must also not hold the host's path-list separator (`:` on POSIX, `;` on Windows), so that one entry is one folder.
     > - On a POSIX host the commands assume a Bourne-style login shell (`sh`, `bash`, `zsh` or `dash`), as `cd ... &&` already does (a WSL host runs `sh`). A `csh`, `tcsh` or `fish` login shell is not supported. Values are quoted, so `~` and `$HOME` are not expanded there.
     > - `python dev/tools/session.py environment set-host` writes only a string `path_prefix` and no `env`. Add either one by editing the host file by hand; `set-host` still checks the whole file when it writes.
     >
     > ## Host readiness
     >
     > `python dev/tools/remote.py check <host>` also says whether Git on the host can find an author and a committer identity, the name and email Git writes on a commit. It prints only `ready`, `not resolvable` or `unavailable`, never the identity, and exits 0 either way. A host that only runs tests may leave the identity unset. Graph tests that make commits in temporary repositories need it there, or must set their own.
7. **Test-graph page** (`templates/modules/default-on/test-graph.md`, then `dev/modules/test-graph.md` byte for byte). After "MATLAB keep one run for every file (cargo builds each crate once; MATLAB starts slowly) and save at the end." (line 238), add the same two sentences as item 6 on the next line, inside the same paragraph.
8. **Tests** (`tests/test_remote_tool.py`). See "Shown working".
9. **Lockfile.** Run `python install/scaffold.py upgrade --target . --finalize` scoped to `dev/tools/remote.py`, `dev/modules/remote.md` and `dev/modules/test-graph.md`. Commit the lock rows in the same commit.

### Commit 2: Windows names in the graph's `child_env` (part 4)

1. **`child_env`** (`native.py`, both copies). On `os.name == 'nt'`, keep a variable when `key.upper()` is in `{name.upper() for name in HOST_ENV}`; elsewhere keep it when `key in HOST_ENV`, as today. `HOST_ENV` is read at each call, so tests that add names to it keep working. `PATH` and `extra` are applied as today. The docstring gains:
   > Promises:
   > - Keep only the host variables named in ``HOST_ENV``: on Windows, where Python upper-cases every name, compare upper-cased names; elsewhere compare exact names.
   > - Set ``PATH`` to the system default, then apply ``extra``.
2. **Test** (`tests/test_native_runners.py`). See "Shown working".
3. **Lockfile.** Scoped `--finalize` on `dev/tools/_test_graph/languages/native.py`, in the same commit, with the same `intent.py list` check first.

### Step 3: direct checks on Cairn's two hosts

This is the proposal's real-host evidence (Response point 5, Revision part 3, Revision 2). It runs after both commits, from this Mac, on the hosts `linux` and `windows`. The results go into the Implementation closeout. Nothing here is committed.

1. Copy `~/.cairn/remotes.json` to the session scratch folder and record its SHA-256.
2. In the scratch copy, not the live file, give each host `"env": {"REMOTE_ENV_CHECK": "ok"}` and a two-entry list `path_prefix`. Run items 4, 5, 6 and 8 with `CAIRN_REMOTES` naming that scratch copy, so the live file that every session's launchers read is untouched for them (plan review finding 3). For `windows`, the list is its present string (if that string is one folder) followed by `C:\Windows\System32`. For `linux`, it is `/usr/local/bin` then `/usr/bin`.
3. Refresh the two launcher copies from the committed `dev/tools/remote.py`. They are named by `CAIRN_LAUNCHER_CAIRN_REMOTE_LINUX` and `CAIRN_LAUNCHER_CAIRN_REMOTE_WINDOWS`. Neither is set in the agent's shell or the environment record at `afdae7d7a`, so if they are still unset, ask the Maintainer once where the copies live (AGENTS.md, environment entries).
4. Run `python dev/tools/remote.py sync <host>` for each host. This is the first real use of the new command form, because each `sync` step carries the settings.
5. Quick try, each host: `python dev/tools/remote.py run <host> -- {python} -c "import os; print(os.environ['REMOTE_ENV_CHECK'], os.environ['PATH'].split(os.pathsep)[:2])"`. Expected: `ok` and the two prefix folders in order.
6. `python dev/tools/remote.py check <host>` on each host. Record the two Git identity lines and confirm that no name or email appears.
7. Launcher run, each host. This is the only item that needs the live file, because launchers do not see `CAIRN_REMOTES`. Copy the edited scratch file over `~/.cairn/remotes.json` just before the two runs and restore the original (item 9) straight after them. Make a disposable clone of this checkout at the Commit 2 commit. In the clone, add a scratch commit with one test file, `tests/test_remote_env_check.py`, whose one test asserts `os.environ["REMOTE_ENV_CHECK"] == "ok"`. From the clone, run `python dev/tools/test_graph.py run --launcher cairn-remote-<host> --files tests/test_remote_env_check.py` with the launcher settings above in the environment. If the clone's graph refuses for a missing interpreter binding, bind it as Cairn's installer does and record the commands. Expected: the test passes on both hosts.
8. Windows names, `windows` host: `python dev/tools/remote.py run windows -- {python} -c "import importlib; n = importlib.import_module('dev.tools._test_graph.languages.native'); print('SYSTEMROOT' in n.child_env())"`. Expected: `True`. Then `python dev/tools/remote.py run windows -- where matlab`. If MATLAB is found, start it once under `child_env()` (`matlab -batch "disp(1+1)"` through `subprocess.run` with `env=n.child_env()`) and record the exit status. If it is not found, record that MATLAB was not checked.
9. Restore `~/.cairn/remotes.json` from the copy and confirm its SHA-256 matches step 1. Refresh the launcher copies again only if a fix to `remote.py` was committed during this step.
10. Before deleting the clone, check it for recorded results (a `test-graph` store in its Git folder), uncommitted changes and commits not on any branch here, as "Working tree and commits" requires. The scratch commit is expected there and is never pushed or merged. Each host's own graph store keeps one result row for `tests/test_remote_env_check.py`; no branch has that file, so no later selection reads it.

### Not changed

- `session.py environment set-host` gains no `env` or list option (Response point 7). `_session/environment.py` is being changed by the #120 and #123 plans.
- The Windows `checkout` character check from the first draft stays dropped (the proposal's Scope delta, wontfix).
- `launch_here`, `_run_here`, the `launcher` mark rules, `identity`, `sync`'s messages and binding step, and every graph name filter other than `child_env`.
- The lock's base cache under `dev/.cairn/base/`.

**Doctrine surface:** none. Descriptive only: the remote and test-graph module pages and the `remote.py` and `native.py` docstrings. `CHANGELOG.md` and `dev/PLANNING.md` change at archive.

## Scope check

The same as the accepted proposal, as amended by its Response, Revision and Revision 2. Two points for the plan review to confirm:

1. **One refusal on an existing key.** Response 2 says "Only new keys can be refused" and that a string `path_prefix` is handled exactly as today. This plan also refuses a `path_prefix` that is neither text, a list nor `null` (a number, `true` or an object). Such a value cannot name a folder, and on POSIX, where `path_prefix` is now applied, it would otherwise be turned into text and put on `PATH`. LHM's patch refuses it too. `set-host` writes only text, and no Cairn page shows another type. `null` is treated as absent, so a file that leaves the key empty that way keeps working. If the review prefers no refusal here, the alternative is to ignore such a value on both systems, which hides the mistake.

   **Maintainer, 2026-12-11.** Claude asked: "Do you allow the #122 plan to refuse a `path_prefix` value that is not text, a list or empty?" The Maintainer answered:

   > yes

   The refusal stands, and the refusal test carries the case `"path_prefix": 7`.
2. **Values LHM already uses.** LHM's posted patch already refused `"`, `%` and control characters in `env` values, so LHM's working host file holds none. This plan adds the refusal of empty values and of the `PYTHON` and `CAIRN_` prefixes (both in the accepted Response). LHM's reported names (`GDAL_DATA`, `PROJ_LIB`, `PROJ_DATA`, `GDAL_DRIVER_PATH`, `MKL_THREADING_LAYER`) pass. I have not seen LHM's file, so I cannot say it has no empty value.

## Shown working

**Permanent tests**, in `tests/test_remote_tool.py`. Its `Guards:` list already names `load_hosts`, `remote_command`, `main` and `check`; `_check_here` is reached through `main`.
- `test_unsafe_env_or_path_prefix_refuses_the_host_file_before_any_command`. One parameterized test for the promised refusal class. Each case writes a one-host file, points `CAIRN_REMOTES` at it, patches `_ssh` to fail the test if called, and runs `remote.main(["run", <host>, "--", "echo"])`. Each must exit 2 with the host name and the key (`env` or `path_prefix`) on stderr. The cases are the proposal's planted ones plus the list check:
  - Windows host, `{"Path": "C:/x"}`; stderr also says `path_prefix`;
  - Windows host, `{"tmp": "C:/x"}`;
  - POSIX host, `{"PYTEST_ADDOPTS": "-k nothing"}`;
  - Windows host, a value holding `"`;
  - Windows host, a value holding `%`;
  - Windows host, a list `path_prefix` entry holding `;`;
  - POSIX host, an `env` name holding a newline, `{"A\nB": "x"}`, and one starting with a digit, `{"1A": "x"}` (plan review finding 1);
  - POSIX host, `"path_prefix": 7` (plan review finding 2; the Maintainer's word is in the Scope check).
- `test_env_and_path_prefix_come_before_the_command_on_each_system`, parameterized over a POSIX host with a list, a POSIX host with a string (now applied), and a Windows host with a list. Each host has two `env` entries.
  - POSIX: `shlex.split` of the command equals `["cd", <checkout>, "&&", "export", "A=x y", "&&", "export", "B=1", "&&", "export", "PATH=/a:/b:$PATH", "&&", <python>, "-c", "x"]`, with `/a:/b` taken whole in the string case.
  - Windows: the command equals `cd /d "<checkout>" && set "A=x y" && set "B=1" && set "PATH=C:\a;C:\b;%PATH%" && <python> -c x`.
  The existing two command tests stay unchanged and show that a host without the new keys gets today's command.
- `test_check_reports_git_identity_readiness_without_showing_it`, parameterized: (a) a temporary repository with a planted `user.name` and `user.email`; (b) one with `user.useConfigOnly=true` and no identity. The test sets `HOME` and `XDG_CONFIG_HOME` to an empty folder, sets `GIT_CONFIG_NOSYSTEM=1`, removes `EMAIL` and every `GIT_AUTHOR_*` and `GIT_COMMITTER_*` variable, changes into the repository and runs `remote.main(["_check_here"])` with the real Git. It reads output with `capfd`, so a leak through a child's own file descriptors is caught too. Expected: exit 0; in (a) both lines say `ready` and neither planted string appears anywhere in stdout or stderr; in (b) both lines say `not resolvable`.
- `test_check_reports_only_safe_fields` (existing) gains the two identity lines in its expected output. Its mock returns exit 0 for every `git` call, so both say `ready`.

**Permanent test**, in `tests/test_native_runners.py` (it guards `native.py` whole).
- `test_child_env_keeps_the_listed_names_as_the_system_compares_them`, parameterized over Windows and POSIX. It replaces the `os` name inside the `native` module only (`monkeypatch.setattr(layer, "os", SimpleNamespace(name=..., environ=..., defpath=os.defpath))`), so the process's own `os.name` and environment are never changed, and the test runs the same on any host.
  - Windows, environment `{"SYSTEMROOT": ..., "WINDIR": ..., "UNLISTED": ...}`: `child_env()` keeps `SYSTEMROOT` and `WINDIR` and drops `UNLISTED`.
  - POSIX, environment `{"HOME": ..., "home": ..., "UNLISTED": ...}`: it keeps `HOME` and drops `home` and `UNLISTED`.
  Each case also checks that `PATH` is `os.defpath`. The Windows case fails on today's code.

**Direct checks on the hosts.** Step 3 above. They are the only check of the real shells, the real launcher route, `git var` on Linux and Windows, and `SystemRoot` on Windows.

**Twin parity and lock.**
- `cmp` is silent for `remote.py`, `remote.md`, `test-graph.md` and `native.py` against their installs.
- `python install/verify_integrity.py --target .` exits 0 after each commit.

**Runs.**
- While editing: the new and changed tests with `python -m pytest -k`.
- After each commit: `python -B dev/tools/test_graph.py run -n 2 --files` with the files `python -B dev/tools/test_graph.py select <base> HEAD` picks. I expect `tests/test_remote_tool.py` and, for Commit 2, every test file that guards `native.py` whole. If that is more than 10 files, ask the Maintainer to approve the file count, as `dev/rules/testing.md` requires, or leave them to the next batch refresh. The closeout reports the interpreter and counts.
- No cross-platform graph run is part of this plan: the Windows and POSIX branches are covered by the tests above on any host and by the direct checks in Step 3. Host results refresh in the usual batch.
- The independent security checks run at their existing triggers; this plan adds none.

**Not run by this plan:** a test that switches accounts (part 3b is documentation only); MATLAB, if the Windows host lacks it; any host shell other than the login shells of Cairn's two hosts.

### For the Security Review

The proposal's attacker view holds. The host file is the user's own file in their home folder and already names the interpreter that runs on each host, so anyone who can write it can already run code there. The new refusals defend against two other problems: a mistake that silently weakens graph evidence (such as `PYTEST_ADDOPTS=-k nothing`, a `CAIRN_` approval variable, or a temporary folder inside the checkout), and a quoting break on one shell (a `"` that ends the Windows `set "..."` quote, or a `%NAME%` that `cmd` expands). The `"` and `%` refusal applies on every host so that one shared file reads the same everywhere; on POSIX, `shlex.quote` would carry both. The planted cases are the refusal cases above. A further planted case is shown once at implementation and not kept: Security Review finding 1's probe, run through `_unchanged` with `GIT_WORK_TREE` naming the main checkout and one file changed in the private worktree, must return `False`; the command and result go in the closeout. Part 3 adds no refusal; its risk is disclosure of an identity, and the `capfd` test covers it. Part 4 adds no refusal; on Windows it passes the `SystemRoot` that `HOST_ENV` already meant to pass.

Three questions the review may want to answer. I have not changed the accepted refusal list for them.
1. **`GIT_` names.** `env` accepts names such as `GIT_DIR` or `GIT_CONFIG_GLOBAL`. The graph's own Git reads ignore them (`git_read.py` uses a fixed environment), but `remote.py`'s own Git calls on the host do not: `sync`'s fetch and merge, `launch_here`'s fetch and private worktree, and the `_unchanged` check before and after a graph run. Refusing the `GIT_` prefix would be a new refusal beyond the accepted list, so it needs the Maintainer's word.
2. **`!` on Windows.** If a Windows host turns on delayed expansion for `cmd` in its registry, a `!NAME!` in a value would expand. Cairn's command forms already assume the default `cmd`. This plan does not refuse `!`.
3. **Names that differ only in case.** `{"Foo": "a", "FOO": "b"}` is accepted. On Windows the later one wins; on POSIX both are set. This plan does not refuse it.

<!-- cairn:slot verification-commands -->
Run applicable standing prose gates (`claim_check.py`, `link_check.py`, `tests/check_cairn.py`) on the plan, docs and board, and `test_graph.py run -n 2 --files ...` on committed code and test changes.
<!-- cairn:end verification-commands -->

## Plan review -- Claude (Reviewer, subagent) -- 2026-12-11

Role: Reviewer. Verdict: ACCEPT, with six non-blocking items I would fold in before coding. I read the plan and the live files at `8e7013c1d`. I ran `git var` by hand in a scratch repository; I ran no tests, installs, host commands or prose gates.

**What I measured.**
- `cmp` is silent for `remote.py`, `remote.md`, `test-graph.md` and `native.py` against their installs, so the twin claims hold.
- `remote_command` is as the plan says (line 138; POSIX form `cd '<checkout>' && ...`, Windows `set "PATH=<prefix>;%PATH%"` only when `path_prefix` is truthy). Every host command goes through it (lines 212 to 240, 314, 604, 670). `load_hosts` ends on the `os` check, so the new call fits after it.
- `child_env` is `key in HOST_ENV`, with `SystemRoot` the only mixed-case name, so the Windows drop is real. The two tests that monkeypatch `HOST_ENV` (`test_interpreted_rows.py` line 305) work with a call-time read.
- The graph's Python runner passes `os.environ` minus `PYTEST_ADDOPTS`, `PYTEST_PLUGINS` and three `CAIRN_` names to the tests (`runner.py` lines 55 and 331), so `env` does reach ordinary runs. The release run drops `PYTEST_`, `PYTHON`, `CAIRN_NATIVE_RUN_` and `release_env_drop` (`release.py` lines 37 to 44). Both match the page text.
- A launcher's children get only `child_env` (`launcher.py` lines 15, 60, 88), and `identity` calls `load_hosts`, so one bad entry does stop every launcher, as the plan says.
- `git var GIT_AUTHOR_IDENT`, run by me with an empty `HOME`: exit 0 on this Mac (Git guessed a name and address), and `GIT_COMMITTER_IDENT` with `user.useConfigOnly=true` exited 128 with its text on stderr. So the planted case (b) works. `git var` is strict in the same way `git commit` is, so `ready` is a fair word.

**Foundations**

1. **What already exists?** Nothing in the tree already does these jobs. The plan's own `code_map.py --planned` leads agree, and I found no helper that reads `git var` or checks name patterns for a host file. Keeping the `env` steps inline in `remote_command` is right, and `remote.py` cannot import the graph's filters (a launcher copy stands alone and is identified by its hash).
2. **Is the arc complete?** Yes, with the gaps below. Callers, twins, both pages, the lock rows, `set-host` (checked with `load_hosts`, no change needed) and the existing command tests are all named. `path_prefix` has no other reader in the repo (grep).
3. **Is there a simpler set of changes, including fewer tests?** No. The tests are grouped by promise class, and each would fail if its promise broke.

**Findings** (every one non-blocking; each names what closes it)

1. **Say `fullmatch` for the name rule, and test a name with a trailing newline.** The plan says a name "matching" `[A-Za-z_][A-Za-z0-9_]*`. A pattern ending in `$` with `re.match` accepts `"A\n"`, and `export A\n=v` is two shell lines. This file already uses `re.fullmatch` for similar checks, so the risk is small, but it is the one place a mistaken call would turn a refusal into a way past it. Satisfier: write "`re.fullmatch`" in step 1, and add `{"A\nB": "x"}` (and a name that starts with a digit) to the refusal test's cases.
2. **The one refusal on an existing key (Scope check 1): confirm it, and test it.** My recommendation is to keep it. A number, `true` or an object cannot name a folder, `set-host` writes only text, and ignoring it would hide the mistake on both systems. It does go against the Response's "only new keys can be refused", so it needs the Maintainer's word. Satisfier: the Maintainer confirms; add one case (`"path_prefix": 7` on a POSIX host) to the refusal test, so the refusal is guarded and not only described.
3. **Narrow what Step 3 changes in the live host file.** Step 3 rewrites `~/.cairn/remotes.json`, which is the file every other session's launcher reads and which this plan's own text calls shared. A slip there stops other work on this Mac until the SHA-256 is restored. Only the launcher run (item 7) needs the live file; items 4, 5, 6 and 8 are direct `remote.py` commands, and those honour `CAIRN_REMOTES`. Satisfier: do items 4 to 6 and 8 with `CAIRN_REMOTES` pointing at the scratch copy, and edit the live file only for item 7, restoring it straight after.
4. **`%` and `"` are refused on POSIX hosts with no threat there.** The accepted proposal states the rule without a system (line 67 of the archived proposal), and the plan follows it. On POSIX, `shlex.quote` makes both characters safe, so the refusal protects nothing there and rejects a value such as a URL-encoded path. The "For the Security Review" paragraph names only the Windows quoting break. Keeping one rule for one shared file is a fair reason, as Response 6 says for names. Satisfier: add one clause to the module page bullet and the security paragraph: "the `"` and `%` rule applies on every host so one file reads the same everywhere; it is needed only on Windows". No code change asked.
5. **Add one sentence on `GIT_` names, answering question 1.** See the answers below. Satisfier: in the page's `env` section add "`GIT_` names reach every Git command the tool runs on the host (`sync`, a launcher's fetch and worktree, the clean-checkout check); set only `GIT_AUTHOR_*` and `GIT_COMMITTER_*` there on purpose."
6. **The page's login-shell sentence should name the WSL route.** A WSL host runs `sh -c`, not a login shell. One clause closes it: "(a WSL host runs `sh`)". The sentence is otherwise accurate.

**Answers to the plan's three questions.**
1. **`GIT_` names: do not refuse.** `env` is the natural place to give a test-only host `GIT_AUTHOR_NAME` and `GIT_COMMITTER_EMAIL`, which the new `check` lines then report as `ready`; a prefix refusal would remove that. A stray `GIT_DIR` would be a mistake by the file's owner, who can already run code on the host, and it would mostly fail loudly in `sync`. Cost if wrong: a silent change in the clean-checkout check. Finding 5 is the cheap guard. This needs no Maintainer Decision, since it adds nothing.
2. **`!` on Windows: leave it, wontfix.** Delayed expansion is off by default, and the plan's other `cmd` forms already assume the default.
3. **Names differing only in case: leave it, wontfix.** The result is deterministic on each system and the reader sees both names in the file.

**Security read.** Each new refusal and its attacker. (a) `PATH`, `TMP*`, `PYTEST_`, `PYTHON`, `CAIRN_` names: no attacker, since the file's writer already chooses the interpreter; the harm is a mistake that silently weakens graph evidence (`PYTEST_ADDOPTS=-k nothing`) or moves scratch inside the checkout. The planted cases cover it. (b) `"`, `%` and control characters on Windows: input is a value pasted from docs; harm is a broken `set` quote or an expanded `%NAME%`; the planted `"` and `%` cases tell it apart. (c) Empty values: Windows `set "K="` deletes a variable and POSIX sets it empty; accepted in the Response. (d) Part 3 discloses nothing: both streams of `git var` are captured and dropped, and the `capfd` test reads file descriptors too. Part 4 refuses nothing. I see no path from the host file to a place with weaker trust than today.

**Scope-reduction check.** Every outcome the proposal's Response and Revisions accepted has a plan item (shared-file page, `env`, list `path_prefix`, `check` readiness, the account-switching sentence, the `child_env` fix, the real-host evidence). No Scope delta is needed.

**Checks not run.** No test, prose gate, install or host command. The Windows `set` forms, the `export` forms under each host's login shell, and `git var` on Cairn's two hosts are unverified until Step 3. I did not read LHM's host file (the plan says it has not either), so I cannot say its values pass the empty-value refusal.

**Questions for the Maintainer.** One: confirm finding 2, the refusal of a `path_prefix` that is not text, a list or `null`.

## Security Review -- Claude (Security Reviewer, subagent) -- 2026-12-11

Role: Security Reviewer. Verdict: ACCEPT, with two non-blocking findings. I read the plan, the plan review and the code at `2c1c33e05`: `remote.py`, `HOST_ENV` and `child_env` in `native.py`, the fixed Git environment in `git_read.py` and the remote page. I ran one probe of today's `_unchanged` in a scratch folder and then deleted it, plus two one-line shell checks. I ran no test, install or host command, and no prose gate except `claim_check.py` on this file.

**Threat model.** I agree with the plan. The host file belongs to its owner and already names the interpreter each host runs, so anyone who can write it can already run code there. Sharing the file adds no new writer, because each project's agents could already edit it. The new refusals guard against mistakes and quoting breaks, not against an attacker. I found no route from the host file into a place with weaker trust than today.

**What I checked and found sound.**
- `remote_command` has no caller outside `remote.py`. Outside it, only `_session/environment.py` imports `remote.py`, and only to call `load_hosts` (git grep). Every host therefore passes `load_hosts` before any command is built, so leaving the `env` name unquoted is safe once `_check_settings` has run. This makes the plan review's finding 1 (`re.fullmatch`) load-bearing. With `re.match`, a name such as `A;B` would pass on its first letter and reach the shell unquoted. I agree with that finding.
- Windows `set "NAME=value"`: inside the quotes, `cmd` takes `&`, `|`, `<`, `>`, `^` and parentheses literally. Only `"` and `%` can break out or expand (`!` too, under delayed expansion). The plan refuses both. The name rule also rejects bash function exports such as `BASH_FUNC_x%%` (bash itself rejects that name; I checked).
- POSIX `export NAME=<shlex.quote(value)>`: single quotes carry any value, so nothing can break out. If the name is one the shell treats as read-only (bash's `SHELLOPTS` or `UID`), `export` fails and the `&&` chain stops, so the command fails safe.
- The `PYTHON` refusal also protects the remote half itself. `remote.py _run_here` starts after the `env` steps, so without the refusal a `PYTHONPATH` could shadow the modules that check the bundle's SHA-256.
- Part 3: `git var` reads only config and identity for these two names. It runs no hook, editor or pager, so a checkout's own config cannot make it run code. Both output streams are captured. `TimeoutExpired` is a `SubprocessError`, so a Git that hangs reports `unavailable`. The `capfd` test would catch a leak through a child's file descriptors.
- Part 4 adds exactly one name to what native children get on Windows: `SYSTEMROOT`, the only mixed-case name in `HOST_ENV`, which that list was already meant to pass. Its value is a system folder, not a secret. POSIX behavior does not change.

**Findings** (both non-blocking; each names what closes it)

1. **A `GIT_` location name voids the launcher's "no change before and after" check.** `remote.py` promises that a launcher run happens in a private worktree "with no change before and after; otherwise the remote half exits 3 and the run gives no pass". `_unchanged` checks this with `git -C <worktree> status`. Git applies `GIT_WORK_TREE`, `GIT_DIR` and `GIT_INDEX_FILE` from the environment ahead of `-C`. My probe used a repository, a detached worktree at its commit and one changed file in that worktree. Today's `_unchanged` returned `False` with no `GIT_` names set. With `GIT_WORK_TREE` pointing at the main checkout at the same commit, it returned `True`. `git worktree add` also succeeded with that setting, so a whole launch would run. A host checkout at the synced commit is the normal state.
   The gap is not new. A shell profile can already set the variable, and the remote page already says profile variables reach every run. The plan makes it a one-line setting in a shared file, and it refuses `PYTEST_`, `PYTHON` and `CAIRN_` for the same harm ("would change what a run checks"). The plan review's answer still holds: no `GIT_` refusal, so `GIT_AUTHOR_*` and `GIT_COMMITTER_*` stay usable. The fix below refuses nothing.
   Satisfier: in `remote.py`, make `_git` pass `env={key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}`. This follows `git_read.py`, which already runs the graph's own Git reads with a fixed environment. The test command still gets the full environment. Move `_git` out of "Not changed". At implementation, show the planted case once: rerun the probe above through `_unchanged`, expect `False`, and record the command and result. No permanent test is needed. The plan review's doc sentence (its finding 5) then covers the rest: `GIT_` names still reach `sync`, `clean`, `check` and the tests. The alternative is `wontfix`, with this residual risk named on the page. Only that choice needs the Maintainer.
2. **The page says `env` never reaches native children, but some names do.** In item 5, the `env` bullet says `env` "does not reach native-language children (MATLAB, R, compiled code), which get only the graph's short list of host variables." `child_env` keeps every name on `HOST_ENV` (`native.py` line 59). The plan refuses only three of those names, `TMPDIR`, `TMP` and `TEMP`, so an `env` entry can set the other eleven, including `HOME`, `LANG` and `MLM_LICENSE_FILE`. Part 4 adds `SystemRoot` on Windows. Setting a MATLAB license server in `env` is a likely real use, so the sentence misleads in a way that matters. Satisfier: replace the clause with "It reaches native-language children (MATLAB, R, compiled code) only for names on the graph's short list of host variables, such as `LANG` and `MLM_LICENSE_FILE`."

**Answers to the plan's three questions.**
1. `GIT_` names: do not refuse them in `env`. I agree with the plan review. Close finding 1 in `_git` instead.
2. `!` on Windows: I agree, `wontfix`. Delayed expansion is off unless the host's registry turns it on, and every existing `cmd` form already assumes the default.
3. Names that differ only in case: I agree, `wontfix`. Each system gives a fixed result. Every refusal compares upper-cased names, so no refused name gets through in a different letter case.

**Each new refusal, as "Review rules" asks.** I agree with the plan review's security read, points (a) to (d), and add one point. The refusal of a non-text `path_prefix` (Scope check 1) has no attacker either. Its harm would be a number or an object written onto `PATH` as text on POSIX, which now applies `path_prefix`. I read only the key names and types in `~/.cairn/remotes.json`. Cairn's `linux` host has no `path_prefix` and `windows` has a string, so Commit 1 changes neither host's command until Step 3 adds the new keys.

**Residual risk** (no finding). A launcher's identity is its name, its SSH host and the file's hash. The host file's `python`, `path_prefix` and now `env` are not part of it. So graph results from one host look the same before and after an `env` change, as they already do for `python` and `path_prefix`.

**Checks not run.** No test, install, host command or prose gate other than `claim_check.py` on this file. The probe ran today's `_unchanged` on this Mac only, not on Cairn's hosts. I did not check how Windows OpenSSH hands the string to `cmd`, beyond what today's commands already rely on.

**Questions for the Maintainer.** None, unless the plan's author prefers `wontfix` for finding 1.

### Review disposition -- Claude (Implementation author) -- 2026-12-11

I accept every finding from both reviews. The plan is revised in place and marked `ready-to-implement`.

**Plan review.**
1. **Accepted.** Commit 1 item 1 now requires `re.fullmatch` for the name rule and says why: `remote_command` writes the name unquoted. The refusal test gains `{"A\nB": "x"}` and `{"1A": "x"}` on a POSIX host.
2. **Accepted, with the Maintainer's word.** Claude asked: "Do you allow the #122 plan to refuse a `path_prefix` value that is not text, a list or empty?" The Maintainer answered, 2026-12-11:

   > yes

   The quotation is also in the Scope check, point 1. The refusal test gains `"path_prefix": 7` on a POSIX host.
3. **Accepted.** Step 3 now edits only a scratch copy. Items 4, 5, 6 and 8 run with `CAIRN_REMOTES` naming that copy. Item 7, the launcher run, puts the edited copy over the live file just before its two runs, and item 9 restores the original straight after.
4. **Accepted.** The page bullet and the security paragraph now say the `"` and `%` rule applies on every host so that one shared file reads the same everywhere, and that it is needed only on Windows. No code change.
5. **Accepted, merged with Security Review finding 1.** The page gains a `GIT_` bullet. Because of that finding's fix, the bullet says these names reach `sync`, `clean`, `check` and the tests, but not a launcher run's own fetch, private worktree and clean-checkout check.
6. **Accepted.** The login-shell sentence now says "(a WSL host runs `sh`)".

**Security Review.**
1. **Accepted: the fix, not `wontfix`.** The new Commit 1 item 4 makes `_git` drop every inherited `GIT_` name, as `git_read.py` does for the graph's own Git reads. The command under test still gets the full environment, and nothing is refused. `_git` is added to the planned-symbols table. The `run COMMIT` docstring promise now says the clean-worktree check uses Git calls that ignore inherited `GIT_` names. At implementation, I will run your probe once through `_unchanged` and record the command and result in the closeout; the expected answer is `False`. No permanent test is added, as you suggest. This needs no Maintainer Decision: it adds a protection and removes none.
2. **Accepted.** The page's `env` bullet now says `env` reaches native-language children only for names on the graph's short list of host variables, such as `LANG` and `MLM_LICENSE_FILE`.

**The three questions in "For the Security Review".** Both reviews give the same answers, and I take them.
1. **`GIT_` names:** not refused in `env`, so `GIT_AUTHOR_*` and `GIT_COMMITTER_*` stay usable. The `_git` change and the page bullet cover the risk.
2. **`!` on Windows:** wontfix. Delayed expansion is off by default, and every existing `cmd` form already assumes the default.
3. **Names that differ only in case:** wontfix. Each system gives a fixed result, and every refusal compares upper-cased names.

Renumbering: Commit 1's items after the new item 4 move up by one (module docstring 5, module page 6, test-graph page 7, tests 8, lockfile 9), and item 7 now cites item 6.

One coordination note. Another session had uncommitted edits to both copies of the test-graph page when I wrote this answer. Commit 1 item 7 edits the same page, so I will check `intent.py list` and `git status` for those paths before that edit, as The work already says.

What I checked for this answer: both reviews as committed at `6ab55236a`, and that each anchor I replaced occurred exactly once. I ran no tests and nothing on a host.

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
