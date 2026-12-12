# Module: remote

<!-- promises: Describes an opt-in tool that syncs a checkout to an SSH host and runs commands or the test graph there, and what it does not do. -->

**Selected when:** the project's tests must also run on another operating system or machine that you reach over SSH,
such as a Linux virtual machine or a Windows virtual machine. Team-gated and opt-in: no preset selects it.

**Adds to:** the project's `dev/modules/` pages (this file) and one standard-library tool, `dev/tools/remote.py`.

## What it does

`python dev/tools/remote.py sync <host>` copies the current branch to the host's checkout. `python dev/tools/remote.py run
<host> -- <command>` runs one command there, with a private scratch folder. `check` and `clean` only report.
`test_graph.py run --launcher cairn-remote ...` runs the whole graph on the host.

Graph launchers read `~/.cairn/remotes.json`. When running `remote.py` directly, set `CAIRN_REMOTES` to use a different
file. Give each SSH host the keys `ssh`, `os` (`posix` or `windows`), `checkout`, `transfer` and `python`.
The tool's docstring shows an example.

On a Windows host, the optional `path_prefix` key puts a folder first on the command's `PATH`. If `sha256sum.exe` is missing from that `PATH`, set `path_prefix` to the folder holding it, such as Git's `usr\bin`, before running `sync`.

For Windows Subsystem for Linux (WSL), use `wsl` with the distribution name in place of `ssh`, set `os` to `posix`, and give `transfer_windows` as the Windows path to the same folder as the Linux `transfer` path. The Windows machine runs the tool, graph and launcher copy. WSL command quoting is unproven on a real host, and launcher execution on Windows has not been checked.

For each named host, keep a real executable copy of `remote.py` outside the checkout, named `cairn-remote-<host>` with no `.py` suffix. Add that name to `[tool.test_graph] launchers` and point its `CAIRN_LAUNCHER_CAIRN_REMOTE_<HOST>` setting to the copy, replacing hyphens in the host name with underscores and using uppercase. The host name must match the host file exactly and use letters, digits or hyphens; the whole launcher name has a 40-character limit. A `"launcher": true` mark on a different host is refused. A copy named `cairn-remote` instead uses the marked host, or the only host when there is no mark. The graph checks each copy's hash against itself, not against `dev/tools/remote.py`; refresh every copy after each edit.

The installer does not configure launchers. The graph hashes only the local copy; the code run on the host is whatever the last `sync` put in its checkout. Run `sync` before the first launcher run and after every edit of the tool, as well as refreshing every local copy.

After the fast-forward, `sync` uses the host's configured Python to run `dev/tools/session.py environment init --confirm` from the merged branch. It creates a missing environment record or reports the existing record and its state. `sync` passes through the command's output and exits successfully when the configured folder is a worktree subfolder. Other refusals make `sync` fail.

The private scratch folder is a default, not a restriction. A tool can ignore `TMPDIR`. Pytest can also use a different folder when `--basetemp` is passed as an argument, through `PYTEST_ADDOPTS`, or in a project's `addopts`; pytest empties that folder when it starts, including any files the user needs. `PYTEST_DEBUG_TEMPROOT` replaces the temporary root. The host's shell environment passes through to the command, so variables set in its shell profile apply to every run.
