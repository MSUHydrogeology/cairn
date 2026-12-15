# Module: remote

<!-- promises: Describes an opt-in tool that syncs a checkout to an SSH host and runs commands or the test graph there, and what it does not do. -->

**Selected when:** the project's tests must also run on another operating system or machine that you reach over SSH, such as a Linux virtual machine or a Windows virtual machine. Team-gated and opt-in: no preset selects it.

**Adds to:** the project's `dev/modules/` pages (this file) and one standard-library tool, `dev/tools/remote.py`.

## What it does

**Before syncing**, confirm the host may receive the current branch, all local tags, and the full history reachable from them. Give each project its own `transfer` folder. After updating the checkout, `sync` tries to delete every other `cairn-*.bundle` in that folder, including bundles from other projects.

`python dev/tools/remote.py sync <host>` transfers the bundle and fast-forwards the host’s checkout. `python dev/tools/remote.py run <host> -- <command>` runs one command there, with a private scratch folder. `check` and `clean` only report. `test_graph.py run --launcher cairn-remote ...` runs the whole graph on the host.

Graph launchers read `~/.cairn/remotes.json`. When running `remote.py` directly, set `CAIRN_REMOTES` to use a different file. Give each SSH host the keys `ssh`, `os` (`posix` or `windows`), `checkout`, `transfer` and `python`. The tool's docstring shows an example.

For Windows Subsystem for Linux (WSL), use `wsl` with the distribution name in place of `ssh`, set `os` to `posix`, and give `transfer_windows` as the Windows path to the same folder as the Linux `transfer` path. The Windows machine runs the tool, graph and launcher copy. WSL command quoting is unproven on a real host, and launcher execution on Windows has not been checked.

For each named host, keep a real executable copy of `remote.py` outside the checkout, named `cairn-remote-<host>` with no `.py` suffix. Add that name to `[tool.test_graph] launchers` and point its `CAIRN_LAUNCHER_CAIRN_REMOTE_<HOST>` setting to the copy, replacing hyphens in the host name with underscores and using uppercase. The host name must match the host file exactly and use letters, digits or hyphens; the whole launcher name has a 40-character limit. A `"launcher": true` mark on a different host is refused. A copy named `cairn-remote` instead uses the marked host, or the only host when there is no mark. The graph checks each copy's hash against itself, not against `dev/tools/remote.py`; refresh every copy after each edit.

The installer does not configure launchers. The graph hashes only the local copy; the code run on the host is whatever the last `sync` put in its checkout. Run `sync` before the first launcher run and after every edit of the tool, as well as refreshing every local copy.

After the fast-forward, `sync` uses the host's configured Python to run `dev/tools/session.py environment init --confirm` from the merged branch. It creates a missing environment record or reports the existing record and its state. `sync` passes through the command's output and exits successfully when the configured folder is a worktree subfolder. Other refusals make `sync` fail.

### Share one host file across projects

Give each project a distinct prefix for its host entries, such as `project-linux`, and use only the matching host-specific launcher copies, such as `cairn-remote-project-linux`. Omit the `launcher` mark from every entry in a shared file. The tool checks the whole file before using it, so an invalid entry prevents all projects from using it.

### Set the host command environment

- `path_prefix` puts folders first on `PATH` on POSIX and Windows. Use a list of folder strings or a single string containing the whole prefix. On Windows, if `sync` cannot find `sha256sum.exe`, add its folder to `path_prefix`, such as Git's `usr\bin`.
- `env` maps environment variable names to text values. Names may contain letters, digits and underscores, starting with a letter or underscore. The tool reserves `PATH`, `TMPDIR`, `TEMP`, `TMP` and names beginning with `PYTEST_`, `PYTHON` or `CAIRN_`, regardless of case. Use `path_prefix` for `PATH`.
- Each `env` value and each `path_prefix` list entry must be nonempty UTF-8 text without double quotes, percent signs or control characters. Windows needs the quoting restrictions, and both systems apply them so the file has one rule. Put one folder in each list entry. The separator is `:` on POSIX and `;` on Windows.
- The settings apply to the shell that starts `run` and graph runs. The release Python runner removes shell variables such as `PWD` and variables listed in `release_env_drop`. The graph's native-language children use a runner-supplied `PATH` and inherit only variables on the graph's short host list, such as `LANG` and `MLM_LICENSE_FILE`.
- `GIT_` variables reach `sync`, `clean`, `check` and the command under test. The launcher's own Git calls ignore them when fetching, making its private worktree and checking it for changes.
- On POSIX, use a Bourne-style login shell. The WSL route uses `sh`. The tool passes `~` and `$HOME` literally in these settings.
- Edit the host file directly to set `env` or a list of `PATH` folders. `session.py environment set-host` writes `path_prefix` as a string.

### Read host readiness

`check` reports the checkout commit, visible test process count and last graph run. The Git author and committer lines say `ready` when Git can resolve the name and email it needs to make a commit. They say `not resolvable` when Git cannot find an identity, or `unavailable` when the check cannot run. The values stay private. A missing identity leaves the check successful, so hosts that only run tests can leave both identities unset. Tests that create commits should set their own identities when needed.

### Use private scratch

The private scratch folder is a default, not a restriction. A tool can ignore `TMPDIR`. Pytest can also use a different folder when `--basetemp` is passed as an argument, through `PYTEST_ADDOPTS`, or in a project's `addopts`; pytest empties that folder when it starts, including any files the user needs. `PYTEST_DEBUG_TEMPROOT` replaces the temporary root. The host's shell environment passes through to the command, so variables set in its shell profile apply to every run.

A run's scratch folder and the graph's copy of the source are readable only by the account that started the run. A test that runs part of itself as another account must give that account readable copies of its own inputs. Otherwise that account may import an installed copy of the package instead, with no error.
