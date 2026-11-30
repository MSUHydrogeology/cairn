# Cairn development environments

<!-- promises: Gives maintainers local platform guidance, the Cairn checkout no-link rule, and the procedure for preserving measurements when tracked paths change. -->

Project-local reference, not shipped methodology. Verified 2026-11-03; check
versions again before a new validation run.

## Refuse links in Cairn's own checkout

Cairn's checkout must contain no symbolic links or Windows junctions outside
the root `.git` metadata entry. The layout check rejects tracked Git symlink
entries even when the working file is materialized as ordinary data, and it
checks ignored local entries without reading their targets. A root `.git`
directory or linked-worktree gitfile is excluded; no nested metadata path is.
Run `python tests/check_cairn.py --layout-only` to check a local checkout.
If it reports an entry, leave the target untouched and ask its owner to remove
or replace the link. The unresolved legacy skill link remains a failing
checkout condition until its owner acts; the check grants no exemption.
Non-directory special entries are not opened. An unrecognized Windows
reparse directory makes the inspection incomplete and fails closed.
Windows path rechecks detect observed identity changes but cannot defeat
arbitrary concurrent same-machine directory swaps.

## Preserve local measurement files before updating Cairn

If you have local measurement files to keep, save the script below as
`copy-regular.py` in a private directory outside the checkout. Pause tools
that write measurement files while you copy or restore. Use Python 3.12 or
newer. Each invocation checks every path component without following links
or junctions and copies to a new destination.

1. From the old checkout, run
   `python copy-regular.py <checkout>/dev/measurement <private-backup>/measurement`,
   using the actual path to the saved script. Keep the source until the script
   reports a verified copy. A refused or partial copy leaves the source in place.
2. Pull the change. If Git refuses because a tracked local file changed, keep
   the verified backup and update a clean checkout.
3. Restore needed files using the same script, giving the backed-up file as
   the source and its absent path below `dev/measurement/` as the destination.
   Create any needed parent directories under a verified regular directory.
   The script rechecks both paths during restore. Keep the backup if anything
   is unreadable, linked, unsupported or already present at the destination.

```python
import hashlib
from pathlib import Path
import shutil
import stat
import sys


def mode(path):
    info = path.lstat()
    if stat.S_ISLNK(info.st_mode) or (
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    ):
        raise ValueError(f"Link or reparse point: {path}")
    return info.st_mode


def check_parents(path):
    if ".." in path.parts:
        raise ValueError(f"Use a path without '..': {path}")
    for parent in reversed(path.parents):
        if not stat.S_ISDIR(mode(parent)):
            raise ValueError(f"Parent is not a regular directory: {parent}")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").digest()


def copy(source, target):
    check_parents(source)
    check_parents(target)
    source_mode = mode(source)
    if stat.S_ISDIR(source_mode):
        target.mkdir()
        for child in source.iterdir():
            copy(child, target / child.name)
    elif stat.S_ISREG(source_mode):
        with source.open("rb") as original, target.open("xb") as backup:
            shutil.copyfileobj(original, backup)
        if digest(source) != digest(target):
            raise ValueError(f"Copy did not verify: {target}")
    else:
        raise ValueError(f"Only regular files and directories can be copied: {source}")


original, backup = (Path(value).absolute() for value in sys.argv[1:])
if original == backup or original in backup.parents:
    raise ValueError("Destination must be outside the source")
copy(original, backup)
print(f"Verified copy: {backup}")
```

Historical tracked records are available from the Git snapshot in
`dev/release/README.md`.

## macOS

The canonical project interpreter is
`$HOME/conda_envs/cairn/bin/python3.13` (Python 3.13.13), from the `cairn`
environment that `environment.yml` at the project root describes. Create it
with `mamba env create -p ~/conda_envs/cairn -f environment.yml`. It holds
pytest 9.0.3, `pytest-xdist`, PyYAML, vermin, bandit and pip-audit. Invoke that interpreter explicitly for
Cairn checks rather than relying on the shell's `python`. Keep Python and
pytest at the versions in `environment.yml`: the test graph's saved results are
tied to them.

For Python 3.12 compatibility runs, `$HOME/conda_envs/miniforge3/bin/python3.12`
(Python 3.12.9, pytest 9.0.3) was used on 2026-11-13. It is not the certifying
interpreter.

### Optional parallel graph runs

`pytest-xdist` is in the `cairn` environment, and only there. From the
checkout root, run the graph with `python dev/tools/test_graph_run.py run -n 2`.
The graph runner records a result only when pytest and each worker report
complete collection, outcomes and checkout-local origins. Native certification
and release spot checks use the serial commands in the release procedure.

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

## The VMs: Transfer, Code and the `cairn` environment

Both VMs use one layout for the VM user `cairn`, shared with modflow_tools
(its rules are in the "Test VMs" section of the developer environment page in that
project's docs).

- **`Transfer`** (`C:\Users\cairn\Transfer`, `/home/cairn/Transfer`) holds files
  moved from the Mac: Git bundles and copies of environment files. Leave other
  projects' files there alone.
- **`Code`** holds each project's one long-lived checkout, here
  `C:\Users\cairn\Code\cairn` and `/home/cairn/Code/cairn`. Do not leave
  per-run checkouts, copies, archives or logs in the user's folder; remove what
  you made when its result is committed. Delete only what you made, or what the
  Maintainer approved on a list, and leave other projects' folders to their owners.
- **Moving code.** On the Mac run `git bundle create <name>.bundle 0.9-dev`,
  `scp` it into `Transfer`, and compare SHA-256 on both ends. Clone from the
  bundle the first time. To update, copy a new bundle into `Transfer`, run
  `git fetch <new bundle> 0.9-dev` and `git merge --ff-only FETCH_HEAD` in the
  checkout, then delete the older bundle, so `Transfer` holds only Cairn's
  newest. On Windows clone with `-c core.autocrlf=false` and keep it false
  (issue #95).
- **Environment.** Each VM's Miniconda (Windows `C:\ProgramData\miniconda3`,
  Linux `/home/cairn/miniconda3`) holds an environment named `cairn`, made from
  `environment.yml` at the project root: conda-forge only, with `nodefaults`.
  Call its Python by absolute path, because conda is not on the SSH `PATH`:
  Linux `/home/cairn/miniconda3/envs/cairn/bin/python3.13`, Windows
  `C:\ProgramData\miniconda3\envs\cairn\python.exe`. If `conda env create` does
  not accept channel flags, use `conda create --override-channels -c conda-forge`
  with the file's package list. **Windows is the exception:** it is native ARM64,
  and conda-forge has no ARM64 CPython 3.13, so its `cairn` environment is a
  clone of the base Miniconda's ARM64 Python (3.13.17) with the file's tools
  added from conda-forge (`conda create --clone base`, then `conda install
  --freeze-installed --override-channels -c conda-forge ...`), run with a
  process-only `CONDARC` file that names conda-forge, so the base config stays
  unchanged. Python's patch version differs from the Mac and Linux; the minor
  version and pytest match.
- **Shared Miniconda.** Do not change a base `.condarc` or accept Anaconda's
  channel terms for the project. Run one `conda create` at a time per Miniconda,
  since concurrent runs share a package cache. The `modflow_tools` environment
  sits beside `cairn`; leave it alone.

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

Run Cairn's tests with the `cairn` environment above, which has the same
Python and pytest versions as the Mac and Linux. The ARM64 base Python has no
PyYAML, which `test_model_selection_stub.py` needs, so do not use it for Cairn's
tests. The `cairn` environment is native ARM64; a run on the emulated x64 build
is a separate compatibility check and is recorded as one. The 2026-11-13 native and x64 rerun is in
`dev/measurement/windows-native-rerun-2026-11-13.md`. Run files with `-rfsE` so
setup errors are listed with the failures.

Run in `C:\Users\cairn\Code\cairn` (above). Use a separate disposable folder
only for a measurement that must not touch it, and delete the folder afterward.
Record the Windows interpreter separately from the macOS canonical one; a simulated Windows path test is not native Windows evidence.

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
  `test_web_hosting_security.py` now looks there itself (its 16 nodes passed with
  no `PATH` change), but the helper in
  `test_security_net.py` does not, so for that file put the folder on `PATH`
  for the pytest process only, never system-wide:

  ```sh
  ssh cairn-windows 'cd /d C:\Users\cairn\Code\cairn && set "PATH=C:\Program Files\Git\usr\bin;%PATH%" && C:\ProgramData\miniconda3\envs\cairn\python.exe -m pytest -q -p no:cacheprovider -rfsE <nodes>'
  ```

  The `test_security_net.py` setting was not run. The folder also puts Git's
  `sh.exe` and other POSIX tools ahead of the Windows ones for that process.
- **PyYAML.** The base ARM64 Python has none, so
  `test_model_selection_stub.py::TestFidelityCheck::test_cli_success_no_error_output`
  fails there ("structural validation skipped: PyYAML not installed"). Run
  Cairn's tests under the `cairn` environment, which has PyYAML; do not install
  packages into the base Python without the Maintainer's go-ahead.
- **Git.** `where git` finds `C:\Program Files\Git\cmd\git.exe`
  (2.56.0.windows.4). The Windows worker in `templates/skills/_lib/git_read.py`
  runs real Git only after a test binds the verified helper bytes
  (`bind_verified_source`). A test that calls it unbound gets a failed read
  (`verified-helper-buffer-unavailable`, or `hook-index-repository-unavailable`
  through the hook-index route) and some real-Git tests skip with "Git 2.44 or
  newer is required"; that is a test setup gap, not a missing Git.
- **Gitleaks.** With Maintainer permission, `gitleaks.exe` `8.30.1`
  (`C:\Program Files\Git\cmd\gitleaks.exe`, official `windows_arm64` zip
  `sha256:b95f5e4f5c425cedca7ee203d9afd29597e692c4924a12ed42f970537c72cc0f`,
  binary
  `sha256:200df852fdecbedb19a33960657333cba5e231740bc8968972b507b50f93b194`)
  was installed on 2026-11-18 onto default `PATH`. Vermin and bandit come with
  the `cairn` environment.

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
needed. Concurrent SSH sessions work; keep each project's checkout under
`~/Code/<project>` and its environment in Miniconda, as above. Independent test runs
should use separate working folders. Follow the project's coordination rules
when agents edit a shared checkout, and coordinate shutdown with other users.

| Tool / resource | Verified value |
|---|---|
| Guest | Ubuntu 24.04 LTS, ARM64 (`aarch64`) |
| Python | 3.12.3; `python3 -m venv` works |
| Miniconda | `/home/cairn/miniconda3` (conda 26.9.4, installed 2026-11-30); Cairn's `cairn` environment is Python 3.13.13 |
| Base pytest | 7.4.4; install each project's test dependencies in its venv |
| Git | 2.56.1, selected in SSH sessions |
| Capacity | 2 CPU cores, 3 GiB RAM, 64 GiB virtual disk; use `-n 2` for parallel runs |

Git is built from checksum-verified official upstream source in
`~/opt/git-2.56.1` and selected by the guest's `.bashrc`. Ubuntu's stock Git
and package sources remain intact. This separate Git build needs its own
updates; Ubuntu's package updater does not update it. No host directory is
shared automatically. Move files through `Transfer` and `Code`, as above.

Cairn's Linux Python 3.12 compatibility checks use this VM. Cairn's certifying
run continues to use the canonical macOS Python 3.13 interpreter above.
