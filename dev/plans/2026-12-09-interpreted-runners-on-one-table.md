# Plan: Interpreted-language runners on one table (plan f)

**Source proposal**: dev/proposals/2026-12-07-claude-reference-model-in-eight-more-languages.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`

The proposal stays active until it is archived; heavy tier (Decision 2026-12-07). Implementation starts after plan (e)'s implementer releases its claims. Maintainer directions, verbatim: "find as many places as possible to share code"; "I don't think the languages runners should be different at all unless technical differences between languages require it. Parity. Python doesn't get special treatment for the reference models"; and on Python-only features, "Yes, add it to plan (f)." and "And with the VM handling, I would not view that as something to ship, instead generalize what this is, some sort of project-specific interface through which tests are run. It could be a remote shell or something too".

Proposed paths:
- `dev/tools/_graph/languages/interpreted.py`
- `templates/modules/default-on/_graph/languages/interpreted.py`
- `dev/tools/vm_launcher.py`
- `tests/test_interpreted_rows.py`

## Build summary

All six runners become rows of one table behind one shared interface and one launch interface; each Python-only feature is given to every runner, kept as a real pytest difference, or moved out of the shipped graph.

## What exists

Read at `df7bbff6a` and since; no run. Runner sizes: JavaScript 137 lines, Julia 223, R 238, Rust 358, MATLAB 278, Python 608. `build.py` already serves C, C++, Fortran and Java with a table over `native.py`. The CLI question ("Does having this new CLI allow the plugins to be simplified and standardized?"): not directly; the runners stay independent of `commands.json`, but both share host-program lookup, which one row per language replaces (step 7).

## The work

One commit per step; prose by exact replacement. Each runner keeps its public module names, built by the table as `c/runner.py` does, so tests need import edits only.

1. **`native.py`:** `interface` moves here from `build.py`; add `folder`/`join`, `begin` and `finish`. `build.run` uses them.
2. **`dev/tools/_graph/languages/interpreted.py`: `Row` and one `run`.** A frozen `Row` holds the tool's environment name, default, probe and version rule; driver; refused files; limits; options `refuse_host` and `refuse_collect` (default refusing); and calls in order: `precheck(root)`; `identity_facts(root, config, program)`; `plan(root, config, tracked, runtime, paths) -> (verified, extra_lines)`; `child(runtime, folder, root, config) -> (argv, env)`; `filter(raw) -> (lines, removed)` before the strict `parse_lines` (R's extra lines); `after(root, tracked, runtime, removed)`; and `execute(launch)` and `shape(raw, request)` for the kept differences.
3. **Python-only features, sorted** (read in `python/runner.py`, `plugin.py`, `store.py`):
   - **General, given to every runner.** *Live per-file progress* (`ProgressReader`, `admit_evidence`, `progress_pass`): the shared `execute` runs one child per file and checks each report as it arrives; every row sets `live_progress`. A row option `one_child` keeps one child where start-up is costly (MATLAB). *Parallel files* (`-n`): today the core passes `workers` to every runner and only pytest-xdist uses it. The core does not split files (it knows no frameworks) and the drivers cannot (one process each), so the shared layer does: up to N children at once, each report checked against its own files.
   - **Real pytest difference, kept in Python's `execute`:** xdist controller and worker checks, `-m`, keyword, deselect, `--lf`, stepwise and shuffle seed, the watched-distribution check, and the plug-in origin check. `_valid_results`, `_check_code_reports`, `_check_environment_reports` and `admit_evidence` stay Python's own; their tests change only in imports. Python runs Cairn's own test suite on the working tree, which `begin` (a committed checkout) cannot express.
   - **Cairn-specific, moved out:** managed VM handling: `CAIRN_VM_GRAPH_TEMP` in `store.py` `_ordinary_checkout`, `start_pytest`, and `plugin.py` (`_check_vm_basetemp`, `_DirectTempGuard`, `_managed_pytest_main`, the worker base check), with the `templates/` twins and the names in `graph_release.py`'s scrubbed list. The other five runners hold only `graph_release` calls that already refuse where it is absent; nothing to move.
4. **Kept differences** (each changes how many children run, what the report is or who admits it): *Rust*: three dependent cargo calls per file, text parsers and the compiled-source check. *MATLAB*: JSON report, request file, `VersionInfo.xml` identity with three hosts, real `collect`/`receipts`; `refuse_host` and `refuse_collect` off. *Python*: item 3; both refusals off.
5. **Launch interface.** `native.run_child` is the local launcher and the default. A launcher takes `run_child`'s arguments and returns code, output and report bytes, and answers its own identity (name, host, version). Every child, version probes included, goes through it, so the runtime identity is the launcher's host. `[tool.test_graph] launchers = ["cairn-vm"]` in `pyproject.toml` lists the names a run may pick with `--launcher`; none picked means local. The name resolves through host settings (`CAIRN_LAUNCHER_<NAME>`, an absolute program outside the private checkout), never project settings, and is hashed as a toolchain is.
   - **Cairn's launcher** is `dev/tools/vm_launcher.py`, new, in Cairn's own tree and in no twin or install map. It takes `vm.py`'s ssh, sync and private-temp code and the pytest base guard from item 3; `vm.py graph` selects it.
   - **Evidence.** `runtime.launcher = {name, host, sha256, version}` is in every report. The core already compares `raw['runtime']` with the approved identity after each launch, so another launcher or host is refused; saved per-file results keep it and `status` shows it. Release certification (`collect_native`, `native_receipts`, `_matlab_provenance`, Python's receipts) accepts `local` unless the release roster names the launcher and host. Where `store.py` saves the runtime is read at implementation.
   - **Refusals, by launcher name:** not listed, absent from host settings, inside the checkout, changed between the start and end of the run, or identity unreadable.
   - **Threats.** What a launcher returns is outside input: exit code, output, report and claimed identity come from a program, and perhaps a remote host, that can lie or be replaced. Controls: the strict parsers and validators bind commit, files, cases and runtime, so a forged pass must name them; byte and time limits are enforced by the caller; the launcher's hash is checked at both ends. Not controlled: the evidence says only that launcher L on host H reported it, not that the remote ran the requested checkout; a remote runs tracked code with its own rights.
6. **Release and identity.** `interpreted.py` joins each row's identity like `build.py`. For MATLAB, `graph_release.py` `_matlab_provenance` requires an exact key set: add `interpreted_sha256` (and the launcher fields) to `_MATLAB_HASHES`; `tests/test_native_runners.py` gains a case that accepts the committed set and refuses a missing or foreign one. Whether release code names Python's keys is read at implementation. Twins in `templates/modules/default-on/_graph/languages/`, including `templates/modules/default-on/_graph/languages/interpreted.py`, and `InstallSpec` lines in `install/_scaffold/config.py`. A changed runner fingerprint reruns only the canaries (plan (b) F2(a)); what goes stale is the test files that import the edited code, and the graph's preview gives that count.
7. **The CLI** (after plan (e)) resolves each tool through the row's environment name, default and probe, MATLAB included; a changed probe changes recorded version text.
8. **Count.** The closeout records the measured line count before and after.

Doctrine surface: `templates/modules/default-on/test-graph.md` names the table and the launcher; no `AGENTS.md`, rule or changelog change.

## Scope check

Plan (f), on "Yes, write plan (f)", "Python and MATLAB should use that toolchain as well, and any other languages" and the directions above. It adds the launch interface, a trust boundary.

## Shown working

- `tests/test_native_runners.py`, `tests/test_compiled_runners.py`, `tests/test_reference_model_graph.py` and `tests/test_test_graph_port.py` pass, by file, with import edits only.
- New `tests/test_interpreted_rows.py`, per row, and for the launcher (missing, changed, inside-checkout and foreign-report cases; a remote-labelled report refused as local; progress and `-n` on a stub row): a tool from project settings or inside the checkout is refused; a foreign or malformed report gives no pass (including an R `package` line sent to the JavaScript row); a changed `interpreted.py` changes the identity; and one case records the argument list and environment `run_child` receives and compares them with the runner's Promises (Node's `--permission` flags, Julia's depot and load path, R's `--vanilla`, cargo's offline settings, pytest's fixed list). Skipping `check_scope` in `begin` must fail it for every row.
- The recorded Mac run is the real check: the reference copies' graph tests before and after, same cases and passes. Host, list and time go to the Maintainer first (over ten files).
- Prose gates `claim_check.py`, `link_check.py`, `tests/check_cairn.py`.
- Not run: Linux and Windows. MATLAB and Python run there and were not run there; the other rows refuse; release certification.

## Plan review -- Claude (Internal plan reviewer) -- 2026-12-09

Read at `9063b24e9`: this plan, `native.py`, `build.py`, the JavaScript, Julia and R runners, `graph_release.py` lines 555 to 610, `install/_scaffold/config.py`, plan (e) and the untracked `reference-model/reference_cli.py`. No test run.

1. **The stale-evidence set is every language, not five.** `native.source_hashes` always adds `native.py`'s hash (line 129), and the Python runner (line 580), `build.py` (line 153) and all five interpreted runners call it. Step 1 edits `native.py`, so each recorded run for C, C++, Fortran, Java and Python goes stale as well as the five. Step 4 and "Shown working" name only the five and 25 files. Closes it: say ten languages go stale, and name the before and after run (the Mac list, count and time the Maintainer approves) as covering all ten, or move `begin`, `finish`, `folder`, `join` and `interface` into `interpreted.py` so `native.py` does not change (then only the languages that hash `interpreted.py` go stale). Pick one in the plan.
2. **MATLAB's release check rejects a new identity key.** `graph_release.py` `_matlab_provenance` (lines 569 and 592) requires the runtime's keys to equal exactly `launcher, version, bridge, driver, native` hashes, and compares `native_sha256` to the committed `native.py`. Step 4 has every row language hash `interpreted.py`; for MATLAB that adds `interpreted_sha256` and the release path refuses it. Closes it: either MATLAB does not import `interpreted.py` (its toolchain row lives in `native.py` or stays in its runner, which keeps the CLI lookup through `matlab._default_launcher` as plan (e) has it), or the plan names the `graph_release.py` edit and its release-path test. Leaving MATLAB's row out is the smaller change.
3. **The hook shapes do not fit the three runners as written.** "`facts` (read at identity: Julia's manifest ...)" is wrong for Julia: `_read_setup_folder` needs `tracked` (from `acquisition`) and `runtime['stdlib']` (from the probe), so it runs after identity; R reads its package list inside `identity` with its own `_list_revision` call; JavaScript hashes `package.json` in `identity`. Julia also refuses a `:` in the checkout path before `identity` (line 176) and its extra request line comes from the facts. Closes it: give each hook its call point and arguments in the plan (for example `identity_facts(root, config, program)`, `plan(root, config, tracked, runtime)` returning `(verified, extra_lines)`), and keep Julia's `:` refusal ahead of identity, so the test for it still fails the same way.
4. **Probe arguments differ between the runners and the CLI.** Runner rows probe with Julia's three-line `_PROBE` and R's `_PROBE`; plan (e)'s `reference_cli.py` (lines 63 to 67) probes with `--version`. Step 5 says the CLI reads the rows without saying which probe it uses. Closes it: the CLI resolves the path through the row's environment name and default and takes the version from the row's probe, or the row carries a second `cli_probe`; state which, since a changed probe changes the recorded version text.
5. **The size estimate stands but "expected net 100 to 200" has no evidence for the shared side.** The runner side is read by function size; the 120 added and 30 removed lines are guesses, and the hooks (finding 3) add lines. Step 6's count decides, which is right. Closes it: nothing more than keeping step 6; if the net is under about 100 lines, say so at closeout and let the Maintainer judge whether the table earns its keep (the "one place to fix a launch defect" gain is the stated reason).
6. **"Shown working" tests do not name the moved pieces.** `tests/test_native_runners.py` imports rule functions and `validate_report` wrappers; the plan keeps the rule functions but does not say the five `validate_report` wrappers stay as module names. Closes it: one line, that each runner keeps `identity`, `run`, `validate_report`, `fold`, `collect` and `receipts` as names (built by the table), so the 37 tests need only import edits.

**Foundations** (one line each):

1. **What already exists?** `build.py`'s `Row`, `ROWS` and `interface` are the pattern and are reused; `native.toolchain` and `host_folder` already do host lookup. Python is rightly kept out (it calls only `run_child` and `source_hashes`).
2. **Is the arc complete?** Not yet: finding 1 (all ten languages stale), finding 2 (`graph_release.py`), and the twins list should add `tests/test_interpreted_rows.py` coverage of the template copies; `InstallSpec` lines for `interpreted.py` are named and `config.py` has the other runner lines.
3. **Is there a simpler set of changes?** Smaller: do steps 1 to 4 for JavaScript, Julia and R only, and leave Rust and MATLAB with `begin`/`finish`/`interface` and no row (step 3's row lookups are the part that touches `graph_release.py` and the CLI probe). The plan's own count says the gain is about one launch routine, so the table for two languages that keep their own body buys little.

## Security Review -- Claude Opus 5.5 (Internal Security Reviewer) -- 2026-12-09

Read at `9063b24e9` with `native.py`, `build.py`, the five runners, the Python runner's header, `graph_release.py` lines 65 to 130 and 565 to 630, `store.py` lines 1445 to 1470 and 2431 to 2446, and `reference-model/reference_cli.py` at `3aa76da38`. No test run. Measured by search: no test in `tests/` names `--permission`, `allow-fs`, `R_LIBS_USER`, `JULIA_LOAD_PATH` or `--history-file`. The Internal review's findings 1 (ten languages go stale), 2 (MATLAB's release key set) and 3 (Julia's `:` refusal) are security-relevant and are not repeated here.

**[S1] The child's limits move into table data, and no check would notice one lost.** Each runner's Promises name how its child is started: Node under `--permission` with read access to the checkout and one folder and write access to that folder only (`javascript/runner.py` lines 76 to 85); Julia with no start-up or history file, the temporary depot first, offline, and a load path of the standard library and the setup folder (`julia/runner.py` lines 152 to 165); R with `--vanilla` and a user library that does not exist (`r/runner.py` lines 176 to 185). Step 2 moves these into the row's "argument list and extra environment". Plausible failure: during the move JavaScript's row loses `--permission`, or its write flag gets `{root}`. The 37 tests and the 25 reference files still pass, because these settings only stop a test that misbehaves. The same holds for any later edit to a row. Closes it: `tests/test_interpreted_rows.py` gains one case for each row. It replaces `run_child` with a recorder, runs the row's launch with a fixed folder and root, and compares the argument list and environment with the values the runner's Promises name. That is one check of one promise class, the child's limits.

**[S2] R's report has lines the shared parser refuses, and the hooks have no place to remove them.** R's driver adds `package` and `origin` lines. `r.validate_report` strips them with `split_report` (line 170) before `native.parse_lines`, which refuses any unknown line for every language (`native.py` lines 351 to 373). `check_loaded` then checks them (line 221). Step 2's hooks are `facts`, `plan` and `after`; none runs between the raw report and the parse. Plausible failure: to make R pass, the shared `finish` ignores unknown line kinds. A JavaScript or Julia report could then carry lines nobody checks, and R's `after` could be skipped without any parse error. Closes it: R's row names `split_report` as a report filter that runs before `parse_lines` and hands the lines it removed to `after`. `parse_lines` stays strict. `finish` calls `after` before `check_after` and before it returns evidence. The planned "foreign or malformed report" case includes an R `package` line sent to the JavaScript row.

**[S3] `begin` refuses the host and collection, and MATLAB, and now Python, need both.** Step 1's `begin` holds "refuse the host" and the runners' `refuse_collect`. MATLAB has no host refusal: it names Linux and Windows architectures (`matlab/runner.py` lines 62 to 70). It also collects for release through `collect` and `receipts`. Plausible failure: MATLAB calls `begin` in step 3 and is refused on Linux and Windows and in release collection. Or the refusals become flags that default to off, so a new row runs on every host with no measured sandbox. "Not run: Linux and Windows (refused)" is wrong for MATLAB. Closes it: `begin` takes the host and collection refusals as row options that default to refusing. MATLAB turns both off. The "Not run" line says MATLAB runs on Linux and Windows and was not run there. The MATLAB toolchain lookup stays in its runner, as the Internal review's finding 2 prefers. The CLI already reads it there (`reference_cli.py` lines 46 and 356).

**After this read: the parity direction (`06ecc8d86`).** The Maintainer's "Parity. Python doesn't get special treatment" brings the Python runner into this plan. That runner runs Cairn's own security-tier tests. Its `fold`, `collect` and `receipts` decide what certification admits: whole, unfiltered runs from this root's own plug-in (`python/runner.py` header, `_valid_results`, `_check_code_reports`, `_check_environment_reports`, `admit_evidence`). When the plan is revised, it lists those checks among the technical differences Python keeps. The checks' existing tests then pass with only their import lines changed. S3 applies too: Python runs on all three hosts and collects for release. A direct read at code review settles it.

**Foundations**
1. **What already exists?** `build.interface`'s refusing `collect` and `receipts`, `graph_release._matlab_provenance`, and the CLI's MATLAB lookup through `matlab.runner`. Each is reused above.
2. **Is the arc complete?** On the security side, with S1 to S3 and the Internal findings 1 to 3. The Python part depends on the revision.
3. **Is there a simpler set of changes?** Keeping MATLAB off the table removes S3's lookup half and the Internal review's finding 2 together.

**Briefing for the Maintainer.** S1 is one test case per row. Without it, the child's sandbox settings rest on review alone once they are data. S2 is one row field. It keeps the rule that every language's report refuses unknown lines. S3 is two row options and one corrected line. The parity note sets a condition on the revision, not on this text.

**Not checked.** Any run on any host. Whether Cairn's Linux and Windows hosts have MATLAB. How the Python runner's admission would fit `begin` and `finish`; the revision does not exist yet.

## Response -- plan author -- 2026-12-09

Plan review: 1 corrected by plan (b) F2(a) as the coordinator ruled (step 5). 2 MATLAB stays on the row; the `graph_release.py` edit and its test are named (step 5). 3 each hook has its call point and arguments, Julia's `:` refusal is `precheck`, and R's lines go through `filter` (step 2). 4 the CLI uses the row's probe (step 6). 5 closeout records the measured count (step 7). 6 public names stay (The work). Foundations 3 (leave Rust and MATLAB off) is overruled by the parity direction. Security: S1 is the per-row `run_child` case; S2 is `filter` and `after` with `parse_lines` strict; S3 is the two row options, MATLAB and Python off, and the corrected "Not run" line. The parity note's condition: Python's acceptance checks are listed as kept (step 4).

## Code review -- <reviewer> -- <YYYY-MM-DD>

## Implementation closeout -- <agent> -- <YYYY-MM-DD>

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
