# One VM tool: merge `vm_launcher.py` into `vm.py`

**Author**: Claude
**Status**: accepted
**Proposed tier**: light
**Plan review**: none (light has no plan)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/development-environment.md`, `dev/rules/testing.md`

## Decision summary

Cairn's two VM tools become one file, `dev/tools/vm.py`, and the graph has one way onto a VM: `test_graph.py run --launcher cairn-vm`, with `vm.py graph` retired. The launcher still runs from a copy outside the checkout that the graph hashes before and after each run.

Proposed paths: `dev/tools/vm.py` (merged; `dev/tools/vm_launcher.py` removed).

## Context

`vm.py` (440 lines) syncs, runs, checks, cleans and previews or runs the graph on a VM. `vm_launcher.py` (280 lines) is the file `test_graph.py run --launcher cairn-vm` calls. It already imports `vm.py` for the host file, `ssh` options and the encoded command route, and it ships the same remote half (`_run_here`). Two files for one job means two header texts, two lists of hosts rules, and a launcher whose copy outside the checkout needs `vm.py` beside it to work. The Maintainer: "It looks to me like vm_launcher.py and vm.py can be combined."

The graph (`dev/modules/test-graph.md`) refuses a launcher inside its own working tree, so the launcher is a copy kept elsewhere; the core hashes that copy before its first run and again after.

## Proposal

1. `vm.py` takes over the launcher's commands: `identity`, `run COMMIT -- ARGUMENT ...`, the worktree check (HEAD equals COMMIT, no change, before and after), the process-group stop, and the pytest guard. The `"launcher": true` host key stays and moves into `vm.py`'s header.
2. `vm_launcher.py` is deleted. The host setting `CAIRN_LAUNCHER_CAIRN_VM` names a copy of `vm.py` kept outside the checkout. The copy is a single self-contained file, so it needs nothing beside it, and its SHA-256 is still read before and after a run. The guard that makes direct pytest on a VM use one private base moves with it. `vm.py run` today passes the guard to pytest by module name (`-p dev.tools.vm_launcher`); it will pass `dev.tools.vm`, so pytest imports `vm.py` as a plugin. That import must do nothing beyond definitions (the file has no import-time side effects now, and the plan keeps it so). The remote half runs from the VM's checkout (`dev/tools/vm.py _run_here`), so `vm.py sync` comes before the first launcher run.
3. **One way to run the graph on a VM: `test_graph.py run --launcher cairn-vm`.** Reason: it runs an exact commit in a private worktree and fails unless that worktree is unchanged, so no sync, no VM checkout state and no mismatch between what was approved and what ran; the core also records which launcher file ran. `vm.py graph` runs whatever the VM checkout holds after a sync. `vm.py graph` and its tests go; `sync`, `run`, `check` and `clean` stay for work that is not the graph. The preview, the approved file count, the host's `workers` (`-n`) and `--retry` are the graph's own `run` arguments or host settings, which the launcher forwards; the plan checks all four reach the VM unchanged before `graph` is removed, and keeps `graph` unless all four do.
4. Records: `dev/modules/test-graph.md` and its shipped copy `templates/modules/default-on/test-graph.md` (line about Cairn's own launcher), `dev/rules/development-environment.md` (the `vm.py graph` sentences), `dev/PLANNING.md` (the first-real-run row names `vm.py`), `tests/check_cairn.py` and `tests/test_notice_install.py` (file lists), `tests/test_vm_tool.py` (the guard copy), `tests/test_interpreted_rows.py` (it imports `dev.tools.vm_launcher`), `tests/quality_gate_unused_def_whitelist.py` (the `pytest_load_initial_conftests` entry, which must follow the function to `vm.py`), and a CHANGELOG line.

Costs: one larger file (an estimate: roughly 650 lines once the shared header and loaders merge; not measured). Risk: the copy outside the checkout now has more code than a launcher needs, but it has no more power than before, since both already used the same ssh route. Ongoing burden falls: one file, one header, one hash. The launcher identity (the file's SHA-256) now changes with every `vm.py` edit, so the outside copy is refreshed after each one.

## Rationale

The launcher is a thin wrapper that already depends on `vm.py`; keeping two files makes the outside copy fragile and leaves two ways to run the same graph.

## Alternatives considered

Do nothing: keeps the dependency and two graph routes. Keep `vm.py graph` too: two routes whose results differ in what they prove. Move the shared code to a third module: more files, and the outside copy would need all of them.

## Documentation / doctrine surface

Development tooling and its records only (`dev/` layer, plus the shipped module copy named above); no `docs/methodology/` change.

## Evidence / verification plan

Measured: line counts above (`wc -l`); references found by `grep -rl` for `vm_launcher|vm.py`. Light work, no scientific result. Checks at implementation: the scoped `tests/test_vm_tool.py`, `tests/test_interpreted_rows.py` and `tests/test_notice_install.py`, the unused-definition quality gate (the whitelist entry), `python tests/check_cairn.py`, and the first real VM run (the board row), which this proposal precedes. Not run: the full suite, any VM run.

## Signals the change is wrong

The core's hash check rejects the merged copy, the approved file count does not reach the VM, or a run through the launcher differs from `vm.py graph` on the same commit.

## Scope delta

**Scope delta**: preserved. `vm.py graph` is replaced by the launcher route (**disposition**: accept).

## Review -- Claude Sonnet 5.5 (Developer, proposal reviewer) -- 2026-12-09

Read at `14935815a`. Nothing was run. I checked the proposal against `dev/tools/vm.py`, `dev/tools/vm_launcher.py`, `dev/modules/test-graph.md` and a `grep` for the two names. Findings only.

**[R1] The record list misses the file that tests most of the launcher.** `tests/test_interpreted_rows.py` imports `dev.tools.vm_launcher` (line 39), names it in its header (line 9) and calls `launch_here`, `run`, `identity`, `check_basetemp` and the private `_unchanged` at lines 586 to 713. Item 4 names `tests/test_vm_tool.py` and two file lists but not this file. Also `tests/quality_gate_unused_def_whitelist.py` line 65 whitelists `pytest_load_initial_conftests`, which moves with the guard. Closes it: add both to item 4. The check plan runs only `test_vm_tool.py` and `test_notice_install.py`, so it would not run the tests that break; add `tests/test_interpreted_rows.py`.

**[R2] "Self-contained, needs nothing beside it" is true of the local half only, and the proposal should say so.** The launcher's `run` ships a bundle and then runs `dev/tools/vm.py _run_here` from the VM's own checkout (`vm_launcher.py` `run`, the `remote_command` line), not from the hashed copy. So the hash covers what runs on this machine; the VM half is whatever `vm.py` the VM checkout holds. The merge keeps that, so it is no new risk, but the Risk sentence ("no more power than before") should state the split. A version-skew follows: after the merge the VM's checkout must already hold the new `vm.py` (with the `launch` route) before the first launcher run, or the remote half is the old one. Closes it: one line that `vm.py sync` precedes the first run, and the first-real-run row says so.

**[R3] The `graph` removal check names the preview and file count but not the other two things `graph` does.** `vm.py graph` also passes `-n` from the host's `workers` key (default 2) and `--retry` (`vm.py` lines 375 to 392); the launcher path forwards only the arguments given to `test_graph.py run`. Closes it: add `-n` and `--retry` to the "reach the VM unchanged" check, or say the host `workers` setting is dropped on purpose.

**[R4] The pytest guard's loading route should be named.** `tests/test_vm_tool.py` line 137 copies `vm_launcher.py` beside `vm.py` as "the guard pytest loads". After the merge pytest loads `vm.py` as a plugin, so everything `vm.py` runs at import time now runs inside every direct pytest on a VM. Say which entry loads it (the plugin option or a conftest) and that the import has no side effects beyond the guard.

**[R5] Smaller points.** The 650-line figure is an estimate; the 720 total minus the removed `graph` and shared header should be shown or marked estimated. The `identity` hash changes on every edit to `vm.py`, not only the launcher, so each `vm.py` edit means refreshing the outside copy; state that this is the cost of one file.

Record: the direction (one file, one graph route) is sound, and the Scope delta is stated and accepted by the author. No verdict; R1 and R2 should be folded in before the Decision.

## Decision -- Anthony Kendall (Maintainer) -- 2026-12-09

**Tier**: light

**ACCEPTED.** The Maintainer's words, verbatim:

> "Yes, I accept the VM proposal as written"


## Implementation verification -- Claude Sonnet 5.5 (Developer) -- 2026-12-09

Built as written on `0.11-dev`. Plain summary: `dev/tools/vm.py` now holds the launcher (`identity`, `run COMMIT -- ARGUMENT ...`, the remote worktree check, the process-group stop and the pytest guard); `vm_launcher.py` and `vm.py graph` are gone.

**Measured.** `vm.py` is 643 lines (the proposal estimated about 650; `wc -l`). Tests run: `tests/test_vm_tool.py`, `tests/test_interpreted_rows.py`, `tests/test_notice_install.py` passed; `python tests/check_cairn.py` reports no issues. The `redundancy` sub-gate of `tests/quality_gate.py` lists no `vm.py` definition as unused (it reports other, older findings in other files, which I did not touch). Not run: the full suite, any VM run.

**Choices the proposal left open.**
- The checkout lookup (`repo_root.py`) moved from import time into `_repo_root()`, called only by `sync` and `current_branch`. Without it a copy kept outside the checkout would fail on import and the file would not be self-contained, and pytest's plugin import would run it. A new test imports a lone copy of the file from an empty folder.
- `main` tells the two `run` forms apart by the second word: a 40 to 64 character hex commit goes to the launcher, anything else is a host name.
- The route list in `_run_here` is now `run` and `launch`; `graph`, `selected_files` and the host `workers` key are gone (the key is dropped from the header example; a host file that still has it is read as before).
- Record changes: both `test-graph.md` copies, the lock hash of `dev/modules/test-graph.md` (my line only), `dev/rules/development-environment.md`, the board row and first-real-run row in `dev/PLANNING.md`, the two never-shipped lists, the whitelist comment and the CHANGELOG line.

**The four-argument check (item 3).** `core/launcher.py` `forwarded()` passes `--preview`, `--maintainer-approved`, `-n` and `--retry` to the launcher unchanged, so `graph` was removed. Difference to note: `graph` filled `-n` from the host's `workers` (default 2); through the launcher `-n` is whatever the `run` command gives (otherwise the graph's own default).

**Remaining, home: the first-real-run board row.** The outside copy named by `CAIRN_LAUNCHER_CAIRN_VM` must be refreshed from this `vm.py` and the VM checkout synced before the first real run; neither was done here.
