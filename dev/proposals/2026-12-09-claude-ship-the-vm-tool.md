# Ship the VM tool as `remote.py`: an optional `remote` module for SSH hosts, VMs and WSL

**Author**: Claude Sonnet 5.5 (Developer)
**Status**: accepted
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`, `dev/rules/development-environment.md`

## Decision summary

Ship `dev/tools/vm.py` (merged at `f52f7ca0b`) to adopters as its own optional module, `remote`, renamed `remote.py`, so a team can sync a checkout to another machine and run the test graph there over SSH, in a VM or in WSL. Before it ships: generic wording, a WSL connection, and no `install/` import in `sync`. The direct-pytest guard stays Python-only, because each language's runner already gives tests their own temporary folder (the plan confirms the runners not yet read); the module page says so.

Proposed paths:
- `dev/tools/remote.py` (renamed from `dev/tools/vm.py`; source copy `templates/modules/team-gated/remote.py`, where the optional modules' sources live)
- `dev/modules/remote.md` (the module page)
- `tests/test_remote_tool.py` (renamed from `tests/test_vm_tool.py`)

## Context

**Maintainer direction, 2026-12-09**, verbatim:

> "Yes, that would be really cool if it's a generic tool, because many of my own projects use VMs (or SSH, or WSL)"

> "Yes, please, I really like this. I assume it will be heavy"

> "It should probably be called remote.py"

> "Let's start shipping it as part of a remote module"

`vm.py` (643 lines, `wc -l`) is Cairn's tool for the test VMs. Its header says "Cairn's checkout", its examples use this Mac's hosts, it connects only over SSH, and its pytest guard (`managed_pytest_main`) covers direct Python pytest only. Nothing of it has shipped.

## Proposal

1. **Rename, whole.** `vm.py` becomes `dev/tools/remote.py`. Renamed with it: `cairn-vm` to `cairn-remote`; `CAIRN_LAUNCHER_CAIRN_VM` to `CAIRN_LAUNCHER_CAIRN_REMOTE`; `CAIRN_VM_*` to `CAIRN_REMOTE_*` and `CAIRN_VMS` to `CAIRN_REMOTES`; `~/.cairn/vms.json` to `remotes.json`; the plugin module `dev.tools.vm` to `dev.tools.remote`; the test file; and every reference. **Live count** (`git grep -E 'vm\.py|cairn-vm|CAIRN_VM|vms\.json|tools\.vm|test_vm_tool' -- . ':!dev/plans/archive' ':!dev/proposals/archive' ':!dev/strategy/archive'`, read at `594677c3f`): 78 lines in 17 files, 66 lines in 16 files without this proposal. They include `tests/check_cairn.py` (~920) and `tests/test_notice_install.py` (~53), which list `dev/tools/vm.py` as never shipped, and `pyproject.toml` (`launchers = ["cairn-vm"]`, three lines). The plan takes its list from that scan. No upgrade step: `vm.py` never shipped. Cairn's own outside launcher copy and the VM checkouts move to the new name at the first run (`sync`, then refresh the copy).
2. **Wording.** Generic docstring and examples (hosts `linux`, `windows`, `wsl`; "the project checkout"). `test_notice_install.py` and `check_cairn.py` change direction: `dev/tools/remote.py` leaves the never-shipped lists and is owned by the new module's install row.
3. **WSL, end to end.** Today every command but one runs as a shell string `cd <checkout> && <line>` through `ssh`, `sync` copies with `scp`, `load_hosts` requires an `ssh` key and `identity()` reports it. WSL therefore changes four places, not one function:
   * `load_hosts` accepts exactly one of `ssh` or `wsl` per host, and `identity()` reports whichever is set.
   * The transport takes the same shell string: `wsl.exe -d <distro> -- sh -c '<string>'`, so `cd ... &&` keeps working and the SSH path is unchanged.
   * The bundle is copied without `scp`: the host's `transfer` folder is a path the Windows side can write (`\\wsl$\<distro>\...`), written with an ordinary file copy; the existing SHA-256 comparison on both ends is kept.
   * The base64 payload route is unchanged.
   Not measured: whether the `\\wsl$` copy and `sh -c` quoting work as written; the plan settles it on a real WSL host, and if none is available the `wsl` key ships marked untested on the module page.
4. **The direct-pytest guard and the other languages.** The reviewer found that the runners for Rust, Julia, R, JavaScript and the build runner already set `TMPDIR` themselves, and `remote.py run` already points `TMPDIR`, `TEMP` and `TMP` at the per-command folder. The Python guard exists only because it runs inside pytest and can see a second `--basetemp`; a guard for `cargo`, `Rscript` or `julia` would mean reading each tool's arguments, and no refused command is known. So no guard code is added. The module page states that the direct-pytest guard is the only language-specific part, and why: the other languages have no checked option to refuse. The plan checks each remaining language's runner (not yet read); a runner that does not set `TMPDIR` is fixed in that runner, not here. This reads the Maintainer's "Parity. Python doesn't get special treatment." (said of the graph's runners) as satisfied by every language getting the same private scratch folder; the Maintainer can say otherwise.
5. **Install: a module named `remote`.** An optional module, a new entry beside `content-security` and `test-graph` in the module table of `install/_scaffold/config.py` (its `InstallSpec` for `team-gated/remote.py` to `dev/tools/remote.py` and `team-gated/remote.md` to `dev/modules/remote.md`, plus its one-line description row). The installer tables: `config.py` is primary, since it holds each module's files; `layout_catalog.py` is used only by `upgrade.py` (lines ~4814 and ~5266) to map an old path to a new one, so a file with no earlier location needs no row there. I read those uses, not the whole upgrade path; the plan confirms it with `python tests/check_cairn.py` (it reports an unused template when a file is in neither). The lock row is regenerated by the install commands.
6. **Relation to `test-graph`.** `remote` is separate and optional. The graph works without it (local is its default); `remote` is one launcher the graph can call, and it also works alone for `sync`, `run` and `check`. An adopter adds `launchers = ["cairn-remote"]` to `[tool.test_graph]` and sets `CAIRN_LAUNCHER_CAIRN_REMOTE` themselves; the installer writes neither, and the module page says so. `dev/modules/test-graph.md` (~246) and its template twin are rewritten generically ("a launcher such as the `remote` module's tool is a copy kept outside the checkout"), not just renamed.
7. **`sync` and the host's own copy.** `sync` ends by importing `install._scaffold.install.write_local_env` from the host checkout; an adopter checkout has no `install/`, so that step would fail after the merge. It is removed from `remote.py`: `sync` ends after the fast-forward and says the host's interpreter binding is the adopter's own step (the plan names the adopter's command, which I have not traced). The host runs the `remote.py` in its own checkout (`launch` calls `dev/tools/remote.py _run_here` there), so `sync` comes before the first launcher run and after each edit of the tool, the same rule as in Cairn.
8. **Order against the `_test_graph` rename** (`dev/proposals/archive/2026-12-09-claude-rename-graph-package-to-test-graph.md`, accepted, light). That rename starts after shared-helpers group 3 is archived; this work goes after it, so the module page and the plugin line (`-p dev.tools.remote`) are written once against final names. If the rename is delayed, only the paths that name the package wait.

**What it touches.** The 17 files above, `install/_scaffold/config.py`, and the lock file. **Risks.** The tool runs commands on other machines, so it is on the install contract and executable-trust surfaces (Internal Security Review). The hash covers only the local copy; the code that runs on the host is whatever the last `sync` put in its checkout. A missed environment name fails silently (read as unset), so the plan tests each old name is gone and each new one is read. **Cost to keep.** One module, one tool, two transports (SSH, WSL).

## Rationale

The Maintainer's projects use VMs, SSH and WSL, and the graph needs a launcher to run on another machine. This one is written and tested; shipping it costs wording, a transport change and an install entry, while one launcher per adopter costs more.

## Alternatives considered

* Keep it Cairn-only, or keep the name `vm.py`: against the Maintainer's direction.
* SSH only, no WSL: the Maintainer named WSL; it is a four-place change (item 3), not one function, but bounded.
* A guard for every language: no refused command is known (item 4).
* Fold it into `test-graph`: the graph works without it, so a separate optional module costs adopters less.

## Documentation / doctrine surface

The new module page and its source copy; `dev/modules/test-graph.md` and its template twin (generic rewrite); `dev/rules/development-environment.md` by exact replacement; `CHANGELOG.md`. No `docs/methodology/` change; no rule is weakened. The install contract changes by one module.

## Evidence / verification plan

Measured: 643 lines (`wc -l`); the 78-line, 17-file reference count (command above, `594677c3f`). Not measured: WSL behaviour, the remaining languages' `TMPDIR`, the adopter's interpreter-binding command. Checks at implementation: scoped `tests/test_remote_tool.py`, `tests/test_interpreted_rows.py`, `tests/test_notice_install.py`, the layout and upgrade tests, `python tests/check_cairn.py`, `python install/scaffold.py --dry-run` listing the module, a scan returning 0 old names outside archives, a real SSH run and a real WSL run (or the untested mark). No scientific result is touched. Not run: anything, since this is a proposal.

## Signals the change is wrong

WSL cannot be driven through `sh -c` without exposing a quoting hole; `sync` still needs `install/` on an adopter host; or a language's runner turns out not to set `TMPDIR`.

## Scope delta

**Scope delta**: preserved. No accepted outcome is reduced; the first draft's per-language guard code was a design option, replaced in item 4 by the existing runner isolation and a module-page statement.

## Review -- Claude Sonnet 5.5 (Developer, proposal reviewer) -- 2026-12-09

**Tier**: usual (heavy tier agreed, see R6)

Read at `d3d863a02`. Nothing was run. I read the proposal against `dev/tools/vm.py` (643 lines, `wc -l`, matches), `git grep -E 'vm\.py|cairn-vm|CAIRN_VM|vms\.json|tools\.vm'`, `install/_scaffold/layout_catalog.py`, `tests/check_cairn.py`, `tests/test_notice_install.py` and `dev/modules/test-graph.md`. Findings only.

**[R1] Two tests say `vm.py` never ships; the proposal does not list them.** `tests/check_cairn.py` line 920 puts `dev/tools/vm.py` in the "never shipped" set, and `tests/test_notice_install.py` line 53 does the same (`_OWN_ONLY_SCRIPTS`). Shipping a renamed copy makes both wrong. `check_cairn.py` is the repo's own consistency check, so it must be changed in the same step as the install entry, and the plan must say which direction (drop the row, or keep `dev/tools/remote.py` owned by the new install row). Also missing from "What it touches": `pyproject.toml` line 2 (`launchers = ["cairn-vm"]`), `tests/check_cairn.py`, `tests/test_notice_install.py`. The reference scan returns 28 files, 11 of them under archive folders; the list should be taken from that scan, not written by hand.

**[R2] The install entry is described as one row, but the installer has two source lists.** Item 5 names `layout_catalog.py`. `install/_scaffold/config.py` (around line 1308) holds a second table, the install manifest, and `check_cairn.py` reports an "unused template" when a `templates/` file is in neither. Say both are edited, or say which one the other is derived from. I did not trace which is primary.

**[R3] The WSL description does not fit the code.** Item 3 says WSL uses `wsl.exe -d <distribution> --exec ...` with "the same base64 request payload as the SSH route", differing only in "the transport function". In `vm.py` the shell is used by every command except the payload one: `remote_command` builds one string `cd <checkout> && <line>` (lines 130 to 138) and `sync`, `check`, `clean` all send such strings through `_ssh`; `sync` also uses `scp` (line 178), which WSL does not have. `--exec` runs no shell, so `cd ... &&` cannot work there; it needs `wsl.exe --cd`, and the copy needs a different route. `load_hosts` also requires an `ssh` key on every host (`KEYS`, line 87) and `identity()` reports `host["ssh"]`. So WSL is a change to the host file check, to `remote_command` (string to word list), to the copy step and to `identity`, not one function. The proposal already says WSL is unmeasured; state the real size, because "one transport function" is the reason the Alternatives section gives for including it.

**[R4] Item 4 does not say what would be refused, so the check cannot fail.** The Python guard works because it lives inside pytest as a plugin and sees `--basetemp`. For the other languages the runners already set `TMPDIR` themselves (`languages/rust/runner.py` 288, `julia` 142, `r` 219, `javascript` 63, `build.py` 235), and `remote.py run` already points `TMPDIR`, `TEMP`, `TMP` at the per-command folder for every command (`_run_here`, line 511). "Refuses a second override" would mean `remote.py` reading the arguments of `cargo`, `Rscript`, `julia` and the rest and knowing each one's temporary-folder option. `_configured_pytest` (line 480) recognises only the configured Python with `-m pytest`; nothing equivalent exists for other tools. Most likely the per-language check ends at "environment only, no option to guard", which is the proposal's own fallback and would be a documentation line, not code. Name, for each language, the command a user could type that the guard would refuse, or drop the code and keep the one-line statement. As written, "a small runner hook per language" (Cost to keep) may be cost with no guarded case. Note also the guard's parity wording: the Maintainer's rule was said of the graph's runners (`dev/plans/archive/2026-12-09-interpreted-runners-on-one-table.md` line 79), not of this tool; the proposal reads it as covering direct runs on a VM, which is a stretch to confirm with the Maintainer.

**[R5] Two points a Security Review will need that the proposal should frame now.** (a) The "hashed local copy" covers only the local half. `launch` runs `dev/tools/<name>.py _run_here` from the VM's own checkout (line 587), so the code that runs on the host is whatever the last `sync` put there; the Risks paragraph says "executes a hashed local copy" and should say this. (b) `sync` ends by importing `install._scaffold.install.write_local_env` from the host checkout (lines 201 to 203). I did not establish that an adopter checkout holds `install/_scaffold`; if it does not, `sync` fails on every adopter host at its last step, after the merge. Settle this before the module page promises `sync`.

**[R6] Tier and order.** Heavy fits: the tool sends a commit to another machine and runs a command there, and it adds a new install row. I agree with the author. The order against the `_test_graph` rename (item 6) is sound; the module page and the plugin name `-p dev.tools.remote` (line 522) are the places that depend on it.

**[R7] Small points.** `identity()` and the module page must say an adopter adds `launchers = ["cairn-remote"]` to `[tool.test_graph]` themselves; the installer does not write it (I found no installer reference to `launchers`). The test-graph module page line 246 ("Cairn's own launcher is a copy of its development tool `vm.py`") needs a generic rewrite, not only a rename, since adopters now have the tool; the proposal lists the page under exact replacement of names.

Record: shipping it is a reasonable outcome and the rename is mechanical. No verdict. R1 to R3 change the plan's size and should be folded in before the Decision; R4 asks the author to say what item 4 delivers or drop its code.

## Response -- <author> -- <YYYY-MM-DD>

## Maintainer addition -- <YYYY-MM-DD>

## Decision -- <Maintainer> -- <YYYY-MM-DD>

## Decision -- Anthony Kendall (Maintainer) -- 2026-12-09

**Tier**: heavy

**ACCEPTED, with a provision.** The Maintainer's words, verbatim:

> "Accept at the heavy tier, with the provision that there isn't a Python-only part for pytest, that it uses the same other language conventions (bring those to parity, essentially)"

The provision overrides item 4: the direct-pytest guard is not kept as a Python-only part. Python's direct runs on a remote host use the same temporary-folder convention as the other languages' runners, and the plan says how.

