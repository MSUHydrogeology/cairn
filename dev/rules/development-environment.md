# Cairn development environments

<!-- promises: Gives maintainers local platform guidance, including how to preserve measurement files before this repository changes its tracked paths. -->

Project-local reference, not shipped methodology. Verified 2026-11-03; check
versions again before a new validation run.

## Preserve local measurement files before updating Cairn

Before pulling the change that ignores `dev/measurement/`, preserve anything
you changed or added there. Make a new private, regular backup directory outside
the checkout and the managed paths. Do not reuse an existing destination.

1. Inspect every component of the source and destination paths without following
   links or junctions. Stop if a component is a link or junction.
2. Copy only regular files and directories with a local copy operation that
   refuses links, unreadable entries, unsupported types, and destination
   collisions. Keep the originals in place. If the platform cannot check a path
   without following it, stop and use another local method.
3. Compare the copied relative paths and file hashes with the source. Do not
   pull or remove a tracked source until the copy matches.
4. Pull the change only after the copy matches. Keep the backup until you have
   restored the files you still need and checked them.
5. Restore each needed file only to an absent path below `dev/measurement/`. If
   a path already exists, keep both copies and stop; do not overwrite either.
   Check the restored files against the backup before removing the backup.

A collision or any failed check stops the whole copy. Keep both inputs and fix
the destination choice before trying again. Historical Cairn records removed
from tracking can be retrieved from the exact Git snapshot listed in
`dev/release/README.md`.

# macOS

The canonical project interpreter is
`$HOME/conda_envs/lhm/bin/python3.13` (Python 3.13.13). Invoke that interpreter
explicitly for Cairn checks rather than relying on the shell's `python`.

For Python 3.12 compatibility runs, `$HOME/conda_envs/miniforge3/bin/python3.12`
(Python 3.12.9, pytest 9.0.3) was used on 2026-11-13. It is not the certifying
interpreter.

### Optional parallel graph runs

Install `pytest-xdist` only in an isolated development environment. From the
checkout root, run the graph with `python dev/tools/test_graph_run.py run -n 2`.
The graph runner records a result only when pytest and each worker report
complete collection, outcomes and checkout-local origins. Strict release or
native evidence runs refuse xdist workers; use their serial commands.

### Graphical signing prompt

The local Homebrew installation includes `ssh-askpass` 1.5.1. For
`repin.py baseline-install` and manual release-tag signing, select it in the
Maintainer's Terminal before running the signing command:

```sh
export SSH_ASKPASS=/opt/homebrew/bin/ssh-askpass
export SSH_ASKPASS_REQUIRE=force
```

These settings apply to that Terminal and its children; they do not load a key
into `ssh-agent`. No background service was enabled. The existing
[Maintainer-only signing procedure](../../release/REANCHOR_RUNBOOK.md)
still applies. Both signing paths worked with this prompt on 2026-11-03.
It does not apply to `repin.py ceremony`: its signing stage receives only
`HOME`, `PATH`, `TERM` and `LANG`, so the passphrase is typed in the terminal
(see the card at the top of the runbook).

## Windows VM

UTM hosts Windows ARM64. The configured SSH alias is `cairn-windows`.
Authentication stays in the host's SSH configuration; no credentials belong
in this note. Transfers to and from the VMs are authorized (Maintainer, chat
2026-11-12: "All transfers to and from VM are authorized").

The existing base Miniconda interpreter is:

```text
C:\ProgramData\miniconda3\python.exe
```

It reports Python 3.13.17 (ARM64) and pytest 9.2.0; Git reports
2.56.0.windows.4. Miniconda is not on the SSH login's command path: plain
`python` reaches the Windows Store alias and `py` is absent. Use the explicit
interpreter path, for example:

```sh
ssh cairn-windows "C:\ProgramData\miniconda3\python.exe -m pytest --version"
```

The VM's `lhm` conda environment, `C:\ProgramData\miniconda3\envs\lhm\python.exe`,
is an x64 (emulated) Python 3.13.18 with pytest 9.2.0, so a Windows run can use
either the native ARM64 or the x64 build. The 2026-11-13 rerun used both; its
steps and results are in `dev/measurement/windows-native-rerun-2026-11-13.md`.
Run files with `-rfsE` so setup errors are listed with the failures. Use the
x64 `lhm` environment for Windows runs of Cairn's tests: the ARM64 base Python
has no PyYAML, which `test_model_selection_stub.py` needs.

Use a new disposable validation folder rather than overwriting an existing
project checkout. Record the Windows interpreter separately from the macOS
canonical one; a simulated Windows path test is not native Windows evidence.

### Meter profile ownership

Checked 2026-11-17: the VM account's profile directory, `C:\Users\cairn`,
is owned by SYSTEM. Meter requires the final profile directory to be owned by
the account, so that metadata explains its refusal on this VM. Native Meter
validation uses disposable account-owned synthetic profiles; it does not
establish that Meter runs against this account's real profile. No ownership
or permission policy was changed. See the diagnostic follow-up in
the Windows existing-failures record in the historical snapshot described by `dev/release/README.md`.

### Tools and packages the VM does not put on `PATH`

Checked 2026-11-13 by a read-only directory listing and `where` over SSH.

- **OpenSSL.** `test_web_hosting_security.py` (16 setup errors in the x64 run,
  one in the ARM64 run) builds certificate fixtures with `openssl`, through the
  fixture at `tests/test_security_net.py:948`, and stops with
  "openssl is required to generate the A-7 certificate fixtures" when `PATH`
  has none. `where openssl` finds nothing on the VM. The copy found is the one
  Git for Windows ships: `C:\Program Files\Git\usr\bin\openssl.exe`.
  `test_web_hosting_security.py` now looks there itself (its 16 nodes passed on
  the x64 `lhm` environment with no `PATH` change), but the helper in
  `test_security_net.py` does not, so for that file put the folder on `PATH`
  for the pytest process only, never system-wide:

  ```sh
  ssh cairn-windows 'cd /d C:\Users\cairn\<folder> && set "PATH=C:\Program Files\Git\usr\bin;%PATH%" && C:\ProgramData\miniconda3\envs\lhm\python.exe -m pytest -q -p no:cacheprovider -rfsE <nodes>'
  ```

  The `test_security_net.py` setting was not run. The folder also puts Git's
  `sh.exe` and other POSIX tools ahead of the Windows ones for that process.
- **PyYAML.** The base ARM64 Python has none, so
  `test_model_selection_stub.py::TestFidelityCheck::test_cli_success_no_error_output`
  fails there ("structural validation skipped: PyYAML not installed"). The
  `lhm` x64 environment has it and the same node passed. Run that file under
  `lhm`; do not install packages into the base Python without the Maintainer's
  go-ahead.
- **Git.** `where git` finds `C:\Program Files\Git\cmd\git.exe`
  (2.56.0.windows.4). The Windows worker in `templates/skills/_lib/git_read.py`
  runs real Git only after a test binds the verified helper bytes
  (`bind_verified_source`). A test that calls it unbound gets a failed read
  (`verified-helper-buffer-unavailable`, or `hook-index-repository-unavailable`
  through the hook-index route) and some real-Git tests skip with "Git 2.44 or
  newer is required"; that is a test setup gap, not a missing Git.
- **Gitleaks, Vermin and Bandit (installed 2026-11-18).** With Maintainer
  permission, `gitleaks.exe` `8.30.1` (`C:\Program Files\Git\cmd\gitleaks.exe`,
  official `windows_arm64` zip
  `sha256:b95f5e4f5c425cedca7ee203d9afd29597e692c4924a12ed42f970537c72cc0f`,
  binary
  `sha256:200df852fdecbedb19a33960657333cba5e231740bc8968972b507b50f93b194`)
  and `vermin.exe` `1.9.2` (`C:\Program Files\Git\cmd\vermin.exe` and
  `lhm\Scripts\vermin.exe`) were installed onto default `PATH`, and `bandit`
  `1.9.4` was installed in `C:\ProgramData\miniconda3\envs\lhm` (`python -m
  bandit`, not on default `PATH`).

### Compiler, transfers and temporary folders

Measured 2026-11-16 over SSH.

- **.NET compiler.** `C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe`
  exists. It accepts C# 5 only (no string interpolation, no `?.`). The native
  Git fixture in `test_git_read.py` and the stand-in in
  `test_git_read_routes.py` compile with it.
- **Transfers.** `scp <file> cairn-windows:C:/Users/cairn/<name>` works, and
  `tar.exe` is on the SSH login's path. A clean tree for a commit is
  `git archive --format=tar <commit>`, `scp`, then `tar -xf` inside a new folder.

The shell's `python3` may select Python 3.12. Use the explicit canonical interpreter above for Cairn's own certification and record the interpreter used for compatibility checks. Python 3.12 compatibility for the shared Git reader and installed entry points is tracked in the Python 3.12 support plan.

## Shared Linux VM

Verified 2026-11-12. Start **Linux Development** in UTM, then connect from the Mac:

```sh
ssh linux-dev
```

This is a general development VM for projects on this Mac. The SSH alias in
the Mac's configuration selects the `cairn` guest account, dedicated key and
loopback-only connection at `127.0.0.1:2228`. No mouse or keyboard capture is
needed. Concurrent SSH sessions work; use separate project folders under
`~/projects` and a separate `.venv` for each project. Independent test runs
should use separate working folders. Follow the project's coordination rules
when agents edit a shared checkout, and coordinate shutdown with other users.

| Tool / resource | Verified value |
|---|---|
| Guest | Ubuntu 24.04 LTS, ARM64 (`aarch64`) |
| Python | 3.12.3; `python3 -m venv` works |
| Base pytest | 7.4.4; install each project's test dependencies in its venv |
| Git | 2.56.1, selected in SSH sessions |
| Capacity | 2 CPU cores, 3 GiB RAM, 64 GiB virtual disk |

Git is built from checksum-verified official upstream source in
`~/opt/git-2.56.1` and selected by the guest's `.bashrc`. Ubuntu's stock Git
and package sources remain intact. This separate Git build needs its own
updates; Ubuntu's package updater does not update it. No host directory is
shared automatically. Transfer each project's files to its own working folder.

Cairn's Linux Python 3.12 compatibility checks use this VM. Cairn's certifying
run continues to use the canonical macOS Python 3.13 interpreter above.
