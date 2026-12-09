# Plan: One command file and one small CLI for the reference copies (plan e)

**Source proposal**: dev/proposals/2026-12-07-claude-reference-model-in-eight-more-languages.md
**Status**: awaiting-plan-review
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`

The proposal stays active until this plan is archived. Heavy tier, as the proposal's Decision of 2026-12-07 sets. It starts after plan (b)'s step 8 code review closes (that review runs in a detached worktree), because both edit the copies' READMEs and `tests/verify_reference_graph.py`.

Proposed paths:
- `reference-model/commands.json`
- `reference-model/reference_cli.py`
- `tests/test_reference_cli.py`

## Build summary

Cairn writes how to run, plot, test and benchmark each of the ten reference copies once, in one command file read by one small Python CLI, and the READMEs, the verifier and benchmark runs all use it.

## What exists

Read at `e3b6d58e0`; no test run. The commands are written three times: each copy's README (10 files, 33 to 53 lines), `tests/verify_reference_graph.py` (`_build_app` and `_tool`, about 40 lines for C, C++, Fortran and Java only) and one-off scripts such as `/private/tmp/claude-501/s/527265470736/scratchpad/bench/run_all.sh` (10 lines, one per language, with the host paths typed in). The Maintainer noted, 2026-12-09: "Compile is one that not all have". So every language has the same four actions, run, plot, test and benchmark, and a compile step is a language's own optional detail. The Maintainer then added: "I think that the build action should be able to be run independently. But I agree with the auto trigger". So `build` is a fifth user action, run on its own, and the automatic build before the other four stays. The copies differ only in a few ways: a compile step (C, C++, Fortran and Java; Rust's cargo builds itself and Julia precompiles itself), host paths and variables (`CAIRN_JULIA_DEPOT`, `CAIRN_CARGO_HOME`, `CAIRN_GSON`, `CAIRN_MATLAB`), and where `cases/` sits (`../cases` in the source tree, `cases` in a run repository).

Reuse: host programs are already found by `shared.toolchain` in `dev/tools/_graph/languages/native.py` (environment names `CAIRN_CC`, `CAIRN_CXX`, `CAIRN_FC`, `CAIRN_JAVA`, `CAIRN_JAVAC`, `CAIRN_NODE`, `CAIRN_JULIA`, `CAIRN_R`, `CAIRN_CARGO`, `CAIRN_RUSTC`, `CAIRN_MATLAB`) and `host_folder`, with `child_env` for the child's environment; `languages/build.py` already resolves the C-family and Java programs. The CLI calls these and keeps no second table of host settings. Python's interpreter is `sys.executable`; interpreter resolution stays with group 2 of the shared-helpers proposal.

## The work

One commit per step; prose by exact replacement.

1. **Command file and CLI.** `reference-model/commands.json`: per language, the five actions `build`, `run`, `plot`, `test` and `benchmark`, each a list of steps, each step a list of argument strings (no shell, no `cd`; a step may name a `cwd`), plus the language's extra environment and, for C, C++, Fortran and Java only, an optional `build` list of steps. The CLI runs the build list into the output folder (`{out}`) before any action that needs it, once per output folder, and if the build fails it stops with the build's error and runs nothing else; `build` also runs on its own and does the same. For a language with no build list (Python, JavaScript, R, MATLAB, Rust, Julia), `build` prints that there is nothing to build and exits 0, so `--all build` works across all ten. Placeholders: tools by name (`{cc}`, `{cxx}`, `{fc}`, `{javac}`, `{java}`, `{node}`, `{julia}`, `{rscript}`, `{cargo}`, `{matlab}`, `{python}`), host folders (`{julia_depot}`, `{cargo_home}`, `{gson}`), `{project}`, `{cases}` and `{case_reader}` (found by which layout exists), `{out}`, `{case}`, `{revision}` and `{hardware}`. The first word of a step must be a tool placeholder, never a path or program name, so the file cannot choose the program; the host decides it, as for the graph plugins. Every placeholder not in this list is refused. `reference-model/reference_cli.py`: `python -B reference_cli.py <language|--all> <action> [--project DIR] [--out DIR] [--case FILE] [--revision R] [--hardware H] [--dry-run]`. It resolves tools and folders through `native.toolchain` and `host_folder`, runs each step with `native.run_child` and `child_env(extra)`, stops at the first non-zero step and exits with it, and with `--dry-run` prints the resolved steps. `--revision` defaults to `git rev-parse --short HEAD` and `--hardware` to the Mac's CPU name. `--all` runs a language per line and writes each language's log under `--out`, which replaces `run_all.sh`. The CLI refuses a host other than the Mac, as the plugins do. Each command is first read from its copy's README, so the file starts as the commands used today; the Fortran `(cd ...)` block becomes steps with absolute paths and a `cwd`.
2. **READMEs.** In each copy's README the compile, run, plot, test and benchmark blocks become the one CLI line per action, `build` included where the language has a build list, with a pointer to `commands.json` for what it runs and a sentence on the host settings. The graph lines (`test_graph.py run`, `status`) stay: they belong to the installed graph, whose `build.py` stays independent of the command file because it serves any adopter's project. `reference-model/README.md` gets the run-repository recipe's copy of the two files into the project root and the CLI's use. Commit body lists any difference between a resolved step and the README block it replaces.
3. **Verifier.** `tests/verify_reference_graph.py` deletes `_build_app` and `_tool` and runs `run` through the CLI for the table comparison (the CLI builds first where the language needs it); the verifier otherwise keeps its checks. The CLI file joins the identity of what the verifier exports to a run repository.
4. **Test.** `tests/test_reference_cli.py`, in the repository's test header form: (a) every entry of every language resolves with a planted set of tools, every placeholder is known and the first word of every step is a tool placeholder; (b) planted refusals: a step that starts with a path, an unknown placeholder, a tool inside the checkout, a missing host folder, a non-Mac host; (c) a failing step stops the rest and returns its code, and a failed build stops the action with the build's error; (d) `--dry-run` output equals the steps written in the file; (e) `build` on a language with no build list prints that and exits 0, and on one with a build list runs only that list. None needs a toolchain. The standing check that every entry really runs is the verifier's Mac run in step 3 (below).

Doctrine surface: `reference-model/README.md` and the copies' READMEs; no `AGENTS.md`, rule or changelog change (the copies are not shipped).

**Blocks.** A command that cannot be written as plain steps (one that needs a shell) returns to the Maintainer with the cause; the other languages go on.

## Scope check

Plan (e) of the proposal, as the Maintainer directed on 2026-12-09: "My point about the JSON commands were to have a single python function be able to execute everything so we wouldn't need three copies of how to use the functions, we'd only need one. Think of this as a small shared CLI." Differences from the proposal's text: none; the file is JSON named `commands.json`, and the graph commands stay in the READMEs.

## Shown working

- Every entry runs: on the Mac, `python -B reference-model/reference_cli.py --all <action>` for `build`, `run`, `plot`, `test` and `benchmark`, then `python -B tests/verify_reference_graph.py python matlab javascript julia r rust c cpp fortran java` (which now builds through the CLI). The test action runs five files in each of ten languages, over ten files, so host, list and time go to the Maintainer before it, and the runs are recorded through the graph runner (`dev/rules/testing.md`). A benchmark that does not exit non-zero when its head, storage or water-balance check fails is reported, not assumed.
- Same results as today: the demo tables from the CLI's `run` match the Python copy's within the specification's limits (the verifier's existing comparison), and each benchmark's printed medians come from one `--all` run beside the latest `run_all.sh` logs.
- `tests/test_reference_cli.py`, `tests/test_native_runners.py` and `tests/test_reference_model_graph.py`, each by file.
- Prose gates on edited Markdown: `claim_check.py`, `link_check.py`, `tests/check_cairn.py`.
- Not run: Linux and Windows (refused), release certification.

## Plan review -- Internal reviewer (Claude) -- 2026-12-09

Read at `00a6f2e5d` against `native.py`, `languages/build.py`, `verify_reference_graph.py` and the Fortran, Java and MATLAB READMEs. No test run. Findings only.

1. **The `test` action has no content.** The READMEs' test step is the graph (`test_graph.py run`), which the plan keeps out of the command file. Nothing says what a C, C++, Fortran, Java, Rust, R or Julia `test` entry runs. The placeholder list has no `{junit}` (Java's tests need `CAIRN_JUNIT` and `CAIRN_GSON`), no test-file list and no `{rustc}`. "Each command is first read from its copy's README" cannot be followed for `test`. Name what each `test` entry runs (a direct compile-and-run per file, or a call into the graph's runner) and add the placeholders it needs, or drop `test` from the action list.
2. **Steps cannot be written as the plan says.** The Java build is `javac ... src/*.java benchmarks/*.java app/*.java`, and the C family adds `-isysroot "$(xcrun --show-sdk-path)"` (as `_build_app` does). With "no shell", a glob and a command substitution have no form. Add a `{sdk}` placeholder (reuse `build._sdk`) and either a `{glob:...}` placeholder or explicit file lists. Without these the Blocks paragraph would send C, C++ and Java back to the Maintainer on day one.
3. **"The file cannot choose the program" is too strong.** The first word is fixed, but the arguments are free: `javac -processorpath`, `java -javaagent`, `node --require`, `cargo --config` or a `build.rs`, `cc -Xlinker`/`-fplugin`. In a run repository `commands.json` is a tracked file, so a changed file can run code with the user's rights. Either state this as accepted (the test code already runs with the user's rights, as the READMEs say) or add an allowed-flag check. Security Review should rule on it.
4. **Which `commands.json` is read is not stated.** Say it is the file beside `reference_cli.py`, and what `--project` does when the project holds a different copy. The verifier exports both files (step 3), so a mismatch is possible.
5. **`--all` behavior on failure is not stated.** If MATLAB or gfortran is missing, does `--all` stop, skip with a message, or continue and exit non-zero at the end? `run_all.sh` today continues. Pick one and add it to test (c).
6. **Resolution depends on host settings the plan does not list.** `toolchain` needs a `default` for `{cc}` and `{cxx}` (`build.py` finds them with `xcrun --find`) and for `{fc}` (`/opt/homebrew/bin/gfortran`); the plan says the CLI keeps no second table. Say the CLI imports those defaults from `build.py`, not that it rewrites them. Also each `toolchain` call runs the program once for its version; resolve only the tools an action names, so `plot` does not need MATLAB.
7. **`{revision}` default.** `git rev-parse --short HEAD` fails in an exported run repository with no `.git`. Say what it does then (refuse, or require `--revision`).
8. **Reuse.** `build.py` already compiles C, C++, Fortran and Java with its own flag tables (`_FLAGS`) and the commands now appear in `commands.json` too. The plan keeps the two independent for the adopter reason. That is sound for the graph, but record the flags as written twice and add a check (in `test_reference_cli.py` or the verifier) that the CLI's flags and the graph's flags agree for the shared roles, or the Maintainer's "three copies" count stays at two.
9. **Order of work.** The header says this starts after plan (b)'s step 8 closes. The tree shows plan (b)'s fixer still editing `reference-model/*/tests`, `cli.js`, `Groundwater.jl` and `main.jl`, and an untracked `javascript/src/command.js`. Step 2 edits READMEs only, so overlap is small, but the plan should say it claims the READMEs, `verify_reference_graph.py` and `reference-model/README.md` only after (b)'s fixer releases them.
10. **Length.** The plan is about 1,350 words against the 1,000-word target; "What exists" and "Scope check" repeat the proposal's Maintainer quotes and could point to the proposal instead.
11. **Tests (d).** "`--dry-run` output equals the steps written in the file" checks the printer against the file, not the file against what runs today. This is acceptable because the Mac run in "Shown working" is the real check, but say so, as the plan does for the entry check.


## Code review -- <reviewer> -- <YYYY-MM-DD>

## Implementation closeout -- <agent> -- <YYYY-MM-DD>

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
