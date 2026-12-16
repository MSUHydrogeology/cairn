# Cairn development environments

<!-- promises: Gives maintainers local platform guidance, the Cairn checkout no-link rule, native Windows binding evidence requirements, and the procedure for preserving measurements when tracked paths change. -->

Project-local reference. Verified 2026-11-03; check versions before a new validation run.

In a fresh checkout, preview the Python binding with `python dev/tools/session.py environment init`. After the human confirms it, run the displayed `environment init --confirm` command with the selected interpreter. Before testing, run `python dev/tools/session.py environment check` and compare the entries with the project's setup instructions or conventions, including any input folder requirement. For a checkout used to sign releases, include [release signing](#release-signing). Confirm each needed setting under `AGENTS.md` and record it in the untracked worktree record. The check reports missing values as unsettled and identifies values whose declarations were removed.

If you tried a development version that used `environment_settings.json` at the top of `dev/`, keep your edited file as a reference and manually declare the needed settings in each worktree's record. Cairn does not import it automatically. If a development install still records the edited file, review it and run `python install/scaffold.py upgrade --target <repo> --finalize dev/environment_settings.json` to keep it under integrity checking, or save what you need elsewhere, remove it yourself, and use the same command to clear its record. Confirm needed values with the human under `AGENTS.md`. If a declaration has a leftover value, use `environment set declarations NAME <json> --replace` to clear that value, then confirm and record the value again.

## Check Cairn’s layout and documentation

Before review or commit, run `python dev/tools/quality_check.py FILE ...` on changed templates, shipped guidance, and Quickstart. Before review of changes to the tool or template inventory, installer mappings, or repository root discovery, run `python dev/tools/quality_check.py --sub layout`. Resolve any reported failure before proceeding.

Cairn's checkout must contain no symbolic links or Windows junctions outside the root `.git` entry (a directory or linked-worktree gitfile). The layout check also rejects tracked Git symlink entries and checks ignored local entries without reading their targets. If it reports a link, leave the target untouched and ask its owner to remove or replace the link.

## Preserve local measurement files before updating Cairn

To keep local measurement files, save the script below as `copy-regular.py` in a private directory outside the checkout, and pause tools that write measurement files while you copy or restore. Use Python 3.12 or newer. It copies to a new destination without following links or junctions.

1. From the old checkout, run `python copy-regular.py <checkout>/dev/measurement <private-backup>/measurement`, using the actual path to the saved script. Keep the source until the script reports a verified copy. A refused or partial copy leaves the source in place.
2. Pull the change. If Git refuses because a tracked local file changed, keep the verified backup and update a clean checkout.
3. Restore needed files using the same script, giving the backed-up file as the source and its absent path below `dev/measurement/` as the destination. Create any needed parent directories under a verified regular directory. Keep the backup if anything is unreadable, linked, unsupported or already present at the destination.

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

## macOS

The canonical project interpreter is `$HOME/conda_envs/cairn/bin/python3.13` (Python 3.13.13), from the `cairn` environment that `environment.yml` at the project root describes. Create it with `mamba env create -p ~/conda_envs/cairn -f environment.yml`. It holds pytest 9.0.3, `pytest-xdist`, PyYAML, vermin, bandit and pip-audit. Invoke that interpreter explicitly rather than the shell's `python`, and keep Python and pytest at the versions in `environment.yml`: the test graph's saved results are tied to them.

For Python 3.12 compatibility runs, `$HOME/conda_envs/miniforge3/bin/python3.12` is not the release-check interpreter.

### Parallel graph runs

`pytest-xdist` is in the `cairn` environment, and only there. From the checkout root, run the graph with `python dev/tools/test_graph.py run -n 2`. The runner records a result only when pytest and each worker report complete collection, outcomes and checkout-local origins.

### Release signing

Only the Maintainer signs release tags. In a signing checkout, ask the Maintainer to confirm a GitHub-verified address for `RELEASE_EMAIL`. Suggest the global Git email if available. The address will appear on the public tag.

Declare the setting once. If the Maintainer confirmed the global Git address, record it with the second command. Otherwise, supply the confirmed address as a JSON string instead. Use `--replace` on the value command only for a confirmed change.

```bash
python dev/tools/session.py environment set declarations RELEASE_EMAIL '{"kind":"text","description":"GitHub-verified email for signing Cairn release tags."}'
python dev/tools/session.py environment set settings RELEASE_EMAIL "$(git config --global --get user.email | python -c 'import json, sys; print(json.dumps(sys.stdin.read().strip()))')"
python dev/tools/session.py environment check
```

Confirm that `settings.RELEASE_EMAIL` is settled. The [Step 7 script](../release/RELEASE_PROCESS.md#27-step-7-sign-the-tag-locally) selects Homebrew’s `ssh-askpass` for the key prompt when available unless `SSH_ASKPASS` is already set.

## The VMs: Transfer, Code and the `cairn` environment

Both VMs use one layout for the VM user `cairn`, shared with modflow_tools (see "Test VMs" in that project's developer environment page).

- **`Transfer`** (`C:\Users\cairn\Transfer`, `/home/cairn/Transfer`) holds files moved from the Mac: Git bundles and copies of environment files. Leave other projects' files there alone.
- **`Code`** holds each project's one long-lived checkout, here `C:\Users\cairn\Code\cairn` and `/home/cairn/Code/cairn`. Do not leave per-run checkouts, copies, archives or logs in the user's folder; remove what you made when its result is committed, and delete nothing else without the Maintainer's approved list.
- **Moving code.** On the Mac run `git bundle create <name>.bundle <branch> --tags` (`python dev/tools/remote.py sync <host>` does all of this for the current branch), `scp` it into `Transfer`, and compare SHA-256 on both ends. Clone from the bundle the first time. To update, copy a new bundle into `Transfer`, run `git fetch <new bundle> <branch> 'refs/tags/*:refs/tags/*'` (some upgrade tests read release tags) and `git merge --ff-only FETCH_HEAD` in the checkout, then delete the older bundle, so `Transfer` holds only Cairn's newest. On Windows clone with `-c core.autocrlf=false` and keep it false (issue #95).
- **Environment.** Each VM's Miniconda (Windows `C:\ProgramData\miniconda3`, Linux `/home/cairn/miniconda3`) holds an environment named `cairn`, made from `environment.yml` at the project root: conda-forge only, with `nodefaults`. Call its Python by absolute path, because conda is not on the SSH `PATH`: Linux `/home/cairn/miniconda3/envs/cairn/bin/python3.13`, Windows `C:\ProgramData\miniconda3\envs\cairn\python.exe`. If `conda env create` does not accept channel flags, use `conda create --override-channels -c conda-forge` with the file's package list. **Windows is the exception:** it is native ARM64, and conda-forge has no ARM64 CPython 3.13, so its `cairn` environment is a clone of the base Miniconda's ARM64 Python (3.13.17) with the file's tools added from conda-forge (`conda create --clone base`, then `conda install --freeze-installed --override-channels -c conda-forge ...`), run with a process-only `CONDARC` file that names conda-forge, so the base config stays unchanged. Python's patch version differs from the Mac and Linux; the minor version and pytest match.
- **Shared Miniconda.** Do not change a base `.condarc` or accept Anaconda's channel terms. Run one `conda create` at a time per Miniconda. Leave the `modflow_tools` environment alone.

**Only the Mac has the other languages.** The VMs have Python environments only. Node, Julia, R, Rust, MATLAB, the C, C++ and Fortran compilers and Java have not been set up on them. That is a gap in this setup, not a limit of Cairn. So Cairn's only non-Python tests, the reference model's, run on the Mac, and the release check on Linux and Windows takes Python test files only (the `.py` filter in `dev/tools/_test_graph/core/roster.py`). To run other languages on a VM, install their tools there first, then widen that filter.

Use `python dev/tools/remote.py check <host>` to see the checkout commit, visible VM test processes, and latest graph run. It starts no tests. `remote.py clean <host>` checks for checkout changes and leaves all temporary folders alone.

Run the graph on a VM one way: `python dev/tools/test_graph.py run --launcher cairn-remote …` (the host setting `CAIRN_LAUNCHER_CAIRN_REMOTE` names a copy of `remote.py` kept outside the checkout; run `remote.py sync <host>` first and refresh the copy after each edit of `remote.py`). Use `remote.py run <host> -- {python} -m pytest …` for a verified private pytest folder. Other commands get a private default scratch folder and control any paths they choose explicitly. Cairn removes its own temporary folder after the command and reports the path if it cannot safely remove it.

## Windows VM

UTM hosts Windows ARM64. The configured SSH alias is `cairn-windows`. Authentication stays in the host's SSH configuration. Transfers to and from the VMs are authorized (Maintainer, chat 2026-11-12: "All transfers to and from VM are authorized").

The existing base Miniconda interpreter is:

```text
C:\ProgramData\miniconda3\python.exe
```

It reports Python 3.13.17 (ARM64) and pytest 9.2.0; Git reports 2.56.0.windows.4. Miniconda is not on the SSH login's command path: plain `python` reaches the Windows Store alias and `py` is absent. Use the explicit interpreter path, for example:

```sh
ssh cairn-windows "C:\ProgramData\miniconda3\python.exe -m pytest --version"
```

Run Cairn's tests with the `cairn` environment above, not the base Python (it has no PyYAML). The `cairn` environment is native ARM64; a run on the emulated x64 build is a separate compatibility check and is recorded as one (see `dev/measurement/windows-native-rerun-2026-11-13.md`). Run files with `-rfsE` so setup errors are listed with the failures.

Run in `C:\Users\cairn\Code\cairn` (above). Use a separate disposable folder only for a measurement that must not touch it, and delete it afterward. Record the Windows interpreter separately from the macOS one; a simulated Windows path test is not native Windows evidence.

### Interpreter binding evidence

When either the source or shipped interpreter binding changes, or its Windows fixture changes, the implementer checks all eight cases of `test_windows_reparse_points_refuse_binding_access` in the same authorized Windows graph run. Match the eight named variants in the committed [binding tests](../../tests/security/test_git_interpreter_binding_portable.py) to eight passes in the Python plugin's `progress.jsonl` or `results.json` before temporary cleanup. Record the checked revision and Windows interpreter with those outcomes. The saved file result does not list the passing case names. Any missing, failed, or skipped case leaves verification open.

### Meter profile ownership

The VM account's profile directory, `C:\Users\cairn`, is owned by SYSTEM, and Meter requires it to be owned by the account, so Meter refuses on this VM. Native Meter validation uses disposable account-owned synthetic profiles.

### Tools and packages the VM does not put on `PATH`

- **OpenSSL.** Certificate fixtures need `openssl`; with none on `PATH` the tests stop with "openssl is required to generate the A-7 certificate fixtures". The only copy is the one Git for Windows ships: `C:\Program Files\Git\usr\bin\openssl.exe`. `test_web_hosting_security.py` looks there itself, but the helper in `test_security_net.py` does not, so for that file put the folder on `PATH` for the pytest process only, never system-wide:

  ```sh
  ssh cairn-windows 'cd /d C:\Users\cairn\Code\cairn && set "PATH=C:\Program Files\Git\usr\bin;%PATH%" && C:\ProgramData\miniconda3\envs\cairn\python.exe -m pytest -q -p no:cacheprovider -rfsE <nodes>'
  ```

  The folder also puts Git's `sh.exe` and other POSIX tools ahead of the Windows ones for that process.
- **PyYAML.** The base ARM64 Python has none, so `test_model_selection_stub.py` fails there. Run Cairn's tests under the `cairn` environment; install nothing into the base Python without the Maintainer's go-ahead.
- **Git.** `where git` finds `C:\Program Files\Git\cmd\git.exe` (2.56.0.windows.4). The Windows worker in `templates/skills/_lib/_git_read/worker.py` receives the checked startup, Git, file, process and inspection sources from its parent. It verifies the hashes before loading the supplied bytes. A Git read through it needs no binding. Some real-Git tests skip with "Git 2.44 or newer is required"; that is a test setup gap, not a missing Git.
- **Vermin and bandit** come with the `cairn` environment.

### Compiler, transfers and temporary folders

- **.NET compiler.** `C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe` exists. It accepts C# 5 only (no string interpolation, no `?.`). The native Git fixture in `test_git_read.py` and the stand-in in `test_git_read_routes.py` compile with it.
- **Transfers.** `scp <file> cairn-windows:C:/Users/cairn/<name>` works, and `tar.exe` is on the SSH login's path. A clean tree for a commit is `git archive --format=tar <commit>`, `scp`, then `tar -xf` inside a new folder.

Record the interpreter used for compatibility checks.

## Shared Linux VM

Verified 2026-11-12. Start **Linux Development** in UTM, then connect from the Mac:

```sh
ssh linux-dev
```

This is a general development VM for projects on this Mac. The SSH alias selects the `cairn` guest account, dedicated key and loopback-only connection at `127.0.0.1:2228`. Concurrent SSH sessions work; keep each project's checkout under `~/Code/<project>` and its environment in Miniconda, as above. Use separate working folders for independent test runs, and coordinate shutdown with other users.

| Tool / resource | Verified value |
|---|---|
| Guest | Ubuntu 24.04 LTS, ARM64 (`aarch64`) |
| Python | 3.12.3; `python3 -m venv` works |
| Miniconda | `/home/cairn/miniconda3` (conda 26.9.4, installed 2026-11-30); Cairn's `cairn` environment is Python 3.13.13 |
| Base pytest | 7.4.4; install each project's test dependencies in its venv |
| Git | 2.56.1, selected in SSH sessions |
| Capacity | 2 CPU cores, 3 GiB RAM, 64 GiB virtual disk; use `-n 2` for parallel runs |

Git is built from checksum-verified upstream source in `~/opt/git-2.56.1` and selected by the guest's `.bashrc`; Ubuntu's package updater does not update it. No host directory is shared. Move files through `Transfer` and `Code`, as above.

Cairn's Linux Python 3.12 compatibility checks use this VM.
