# One VM tool: merge `vm_launcher.py` into `vm.py`

**Author**: Claude
**Status**: awaiting-review
**Proposed tier**: light
**Plan review**: required(Internal)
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
2. `vm_launcher.py` is deleted. The host setting `CAIRN_LAUNCHER_CAIRN_VM` names a copy of `vm.py` kept outside the checkout. The copy is a single self-contained file, so it needs nothing beside it, and its SHA-256 is still read before and after a run. The guard that makes direct pytest on a VM use one private base moves with it.
3. **One way to run the graph on a VM: `test_graph.py run --launcher cairn-vm`.** Reason: it runs an exact commit in a private worktree and fails unless that worktree is unchanged, so no sync, no VM checkout state and no mismatch between what was approved and what ran; the core also records which launcher file ran. `vm.py graph` runs whatever the VM checkout holds after a sync. `vm.py graph` and its tests go; `sync`, `run`, `check` and `clean` stay for work that is not the graph. The preview and the approved file count are the graph's own `run` arguments, which the launcher forwards; the plan checks they reach the VM unchanged before `graph` is removed, and keeps `graph` if they do not.
4. Records: `dev/modules/test-graph.md` and its shipped copy `templates/modules/default-on/test-graph.md` (line about Cairn's own launcher), `dev/rules/development-environment.md` (the `vm.py graph` sentences), `dev/PLANNING.md` (the first-real-run row names `vm.py`), `tests/check_cairn.py` and `tests/test_notice_install.py` (file lists), `tests/test_vm_tool.py` (the guard copy), and a CHANGELOG line.

Costs: one larger file (about 650 lines after removing the shared header and loaders). Risk: the copy outside the checkout now has more code than a launcher needs, but it has no more power than before, since both already used the same ssh route. Ongoing burden falls: one file, one header, one hash.

## Rationale

The launcher is a thin wrapper that already depends on `vm.py`; keeping two files makes the outside copy fragile and leaves two ways to run the same graph.

## Alternatives considered

Do nothing: keeps the dependency and two graph routes. Keep `vm.py graph` too: two routes whose results differ in what they prove. Move the shared code to a third module: more files, and the outside copy would need all of them.

## Documentation / doctrine surface

Development tooling and its records only (`dev/` layer, plus the shipped module copy named above); no `docs/methodology/` change.

## Evidence / verification plan

Measured: line counts above (`wc -l`); references found by `grep -rl` for `vm_launcher|vm.py`. Light work, no scientific result. Checks at implementation: the scoped `tests/test_vm_tool.py` and `tests/test_notice_install.py`, `python tests/check_cairn.py`, and the first real VM run (the board row), which this proposal precedes. Not run: the full suite, any VM run.

## Signals the change is wrong

The core's hash check rejects the merged copy, the approved file count does not reach the VM, or a run through the launcher differs from `vm.py graph` on the same commit.

## Scope delta

**Scope delta**: preserved. `vm.py graph` is replaced by the launcher route (**disposition**: accept).
