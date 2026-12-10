# Module: remote

<!-- promises: Describes an opt-in tool that syncs a checkout to an SSH host and runs commands or the test graph there, and what it does not do. -->

**Selected when:** the project's tests must also run on another operating system or machine that you reach over SSH,
such as a Linux virtual machine or a Windows virtual machine. Team-gated and opt-in: no preset selects it.

**Adds to:** the project's `dev/modules/` pages (this file) and one standard-library tool, `dev/tools/remote.py`.

## What it does

`python dev/tools/remote.py sync <host>` copies the current branch to the host's checkout. `python dev/tools/remote.py run
<host> -- <command>` runs one command there, with a private scratch folder. `check` and `clean` only report.
`test_graph.py run --launcher cairn-remote ...` runs the whole graph on the host.

The hosts are described in `~/.cairn/remotes.json` (or the file named by `CAIRN_REMOTES`), one entry per host, with the
keys `ssh`, `os` (`posix` or `windows`), `checkout`, `transfer` and `python`. The file's docstring shows an example.

This page is completed as the tool's behaviour is settled; read the tool's own docstring for what it promises today.

The private scratch folder is a default, not a restriction. A tool can ignore `TMPDIR`. Pytest can also use a different folder when `--basetemp` is passed as an argument, through `PYTEST_ADDOPTS`, or in a project's `addopts`; pytest empties that folder when it starts, including any files the user needs. `PYTEST_DEBUG_TEMPROOT` replaces the temporary root. The host's shell environment passes through to the command, so variables set in its shell profile apply to every run.
