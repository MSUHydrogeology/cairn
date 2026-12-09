# Plan: One command file and one small CLI for the reference copies (plan e)

**Source proposal**: dev/proposals/2026-12-07-claude-reference-model-in-eight-more-languages.md
**Status**: ready-to-implement
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-09
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`

The proposal stays active until this plan is archived; heavy tier (Decision 2026-12-07). Implementation starts after plan (b)'s step 8 fixer releases its claims on the READMEs, `tests/verify_reference_graph.py` and `reference-model/README.md`.

New paths (now present): `reference-model/commands.json`, `reference-model/reference_cli.py`, `tests/test_reference_cli.py`.

## Build summary

Cairn writes how to build, run, plot, test and benchmark each of the ten reference copies once, in one command file read by one small Python CLI that works only in the modeling folder's run repositories, and the READMEs, the verifier and benchmark runs all use it.

## What exists

Read at `e3b6d58e0`; no test run. The commands are written three times: each README, `tests/verify_reference_graph.py` (`_build_app`, `_tool`; `_prepare` exports a run repository from committed inputs) and one-off scripts such as `/private/tmp/claude-501/s/527265470736/scratchpad/bench/run_all.sh`. Reuse: `native.py` (`toolchain`, `host_folder`, `run_child`, `child_env`) and `languages/build.py` (tool defaults, `_FLAGS`, `_sdk`, `_jar`). The CLI imports these and keeps no second table of tools or flags. The graph's own `build.py` stays independent of the command file because it serves any adopter's project.

**Maintainer words, 2026-12-09.** "Compile is one that not all have", then "I think that the build action should be able to be run independently. But I agree with the auto trigger", then "Test should run through the graph for every language", "this should not work in scratch directories, it should work in our configured modeling directory." and "This shouldn't be a per-language setting", then "Those two folders should be in the julia folder", clarified as "Yes you are right! Those were two different languages".

## The work

One commit per step; prose by exact replacement.

1. **Command file and CLI.** `reference-model/commands.json` and the CLI `reference-model/reference_cli.py`. The file holds, per language, the actions `build`, `run`, `plot`, `test` and `benchmark`; a step is a list of argument strings (no shell, no `cd`; a step may name a `cwd`). Only C, C++, Fortran and Java have a `build` list (Rust's cargo and Julia's precompile build themselves). `build` runs that list on its own; every other action except `test` runs it first, once per output folder, and stops with the build's error if it fails. For a language with no list, `build` prints that there is nothing to build and exits 0, so `--all build` works.
   - **Where it works.** One host setting names the modeling folder (default `~/Modeling/cairn-reference-runs`, resolved with `host_folder`). Every action works only in `<folder>/<language>`, the run repository. `{out}` is its `out` folder; any `--out` or project outside it is refused. The CLI exports a missing run repository from committed inputs with `_prepare` (moved here; the verifier imports it) and records the Cairn revision. It exports no CLI files and never deletes; an existing repository whose recorded revision differs from the committed inputs is updated in place: the CLI writes the committed inputs and commits them there, keeping its Git history, and refuses only when that repository has uncommitted changes (Maintainer order, 2026-12-09: run repositories are updated in place, never refused or deleted).
   - **Stores.** Julia's depot is `<folder>/julia/julia-depot` and Rust's Cargo home `<folder>/rust/cargo-home`. Each, and `out`, is listed in that run repository's `.git/info/exclude`. `CAIRN_JULIA_DEPOT` and `CAIRN_CARGO_HOME` stay the graph's optional overrides for adopters; for `test` the CLI sets them to these folders.
   - **`test`.** Runs `python -B dev/tools/test_graph.py run --files <the copy's test files>` in the run repository, so every language's tests go through the graph and its own compile and host settings. The CLI passes `--maintainer-approved N` only when the user typed it, and never adds it.
   - **Placeholders.** Tools (`{cc}`, `{cxx}`, `{fc}`, `{javac}`, `{java}`, `{node}`, `{julia}`, `{rscript}`, `{cargo}`, `{rustc}`, `{matlab}`, `{python}`): defaults from `build.py` or each runner, resolved only for the tools an action names, with `root` the Git top level of the Cairn checkout. `{python}` is `sys.executable` and is not checked. Also `{sdk}` (from `build._sdk`), `{cflags}`, `{cxxflags}`, `{fflags}` (from `build._FLAGS`), `{gson}` (from `build._jar`), `{app}` (the build's own program, allowed as a first word only in a language with a build list), `{cases}`, `{case_reader}`, `{out}`, `{case}`, `{revision}`, `{hardware}`, and a file-list form `{files:<folder>:<suffix>}` the CLI expands from tracked files, never through a shell glob. Any other placeholder is refused.
   - **Safety.** The first word is the host's program; its arguments and the branch's code run with the user's rights, as with pytest, so `commands.json` is reviewed as code. The CLI refuses an extra-environment key that `child_env` already sets (`PATH` and the `HOST_ENV` names). Rust entries set `RUSTC={rustc}` and `CARGO_NET_OFFLINE=true`; no action fetches. Setup that downloads (`Pkg.Registry.add`, `cargo fetch --locked`, the Gson and JUnit jars) stays in the READMEs as one-time setup. Only the `commands.json` beside the CLI is read.
   - **Revision and hardware.** `{revision}` defaults to the short Cairn `HEAD` when the CLI runs in the Cairn tree, with `-dirty` appended when `git status --porcelain` shows changes under the copy, `cases` or `case-reader`; elsewhere `--revision` is required. `{hardware}` defaults to the Mac's CPU name. The CLI refuses a host other than the Mac.
   - **`--all`.** Runs every language, continues past a failure, reports each language and exits non-zero if any failed.
2. **READMEs.** Each copy's blocks become one CLI line per action, with a pointer to `commands.json` and the one-time setup lines. The graph's `status` line stays. `reference-model/README.md`'s recipe is replaced by the CLI's export.
3. **Verifier.** `tests/verify_reference_graph.py` deletes `_build_app` and `_tool`, imports `_prepare` and builds and runs through the CLI for the table comparison; its other checks stay.
4. **Test.** `tests/test_reference_cli.py`, in the repository's test header form, needs no toolchain: (a) every entry resolves with planted tools and only known placeholders, and the first word is a tool or `{app}`; (b) planted refusals: a path as first word, an unknown placeholder, a tool inside the checkout but outside the copy, a missing host folder, a non-Mac host, an extra-environment `PATH`, an `--out` outside the run repository, `{app}` in a language with no build list, a Rust step without offline; (c) a failing step stops the rest, and a failed build stops the action; (d) `--all` continues past a failure and exits non-zero; (e) `build` with and without a list; (f) `test` passes `--maintainer-approved` only when given; (g) the exclude file lists the stores and `out`, and the graph neither counts them as inputs nor refuses the repository; (h) a changed tree gives `-dirty`.

Doctrine surface: `reference-model/README.md` and the copies' READMEs; no `AGENTS.md`, rule or changelog change (the copies are not shipped).

**Blocks.** A command that cannot be written as plain steps returns to the Maintainer with the cause; the other languages go on.

## Scope check

Plan (e) of the proposal, as directed on 2026-12-09 ("Think of this as a small shared CLI."). No difference from it.

## Shown working

- The recorded Mac run is the real check; the test file checks the CLI's logic, not what runs today. On the Mac, `--all` for `build`, `run`, `plot`, `test` and `benchmark`, then `python -B tests/verify_reference_graph.py python matlab javascript julia r rust c cpp fortran java` (which builds through the CLI). The `test` action is five files in each of ten languages, over ten, so host, list and time go to the Maintainer first; runs go through the graph runner (`dev/rules/testing.md`). A benchmark that does not exit non-zero when its own check fails is reported.
- `tests/test_reference_cli.py`, `tests/test_native_runners.py` and `tests/test_reference_model_graph.py`, each by file; prose gates `claim_check.py`, `link_check.py`, `tests/check_cairn.py`.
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

## Security Review -- Claude Opus 5.5 (Internal Security Reviewer) -- 2026-12-09

Read at `00a6f2e5d` with the proposal's Decision and 2026-12-09 direction, the Internal review above (`c1329fd94`), `native.py`, `languages/build.py`, `languages/rust/runner.py`, `tests/verify_reference_graph.py` and the C, C++, Fortran, Java, Julia, Rust, R, JavaScript, MATLAB and Python READMEs. No run. Measured: `os.defpath` is `/bin:/usr/bin` on this Mac, so the child's PATH holds no Homebrew program.

The CLI adds no new way to run code: every action already runs the branch's own model with your rights. The risks are to the evidence it produces (benchmark medians, the verifier's table comparison) and to the proposal's offline promise. Five findings.

**[S1] Ruling on Internal finding 3, and the extra environment.** Arguments: accept them as written, with no allowed-flag check. `commands.json` is tracked code in the same commit as the model it runs; a flag list across ten toolchains would be long and still incomplete (`cc -B`, `cargo --config`, `java -javaagent`). Closes the claim: step 1 replaces "so the file cannot choose the program; the host decides it, as for the graph plugins" with "the first word is the host's program; what it runs, its arguments and the branch's code included, runs with your rights, as with pytest; review `commands.json` as code." The extra environment needs one refusal. `child_env(extra)` lets `extra` overwrite `PATH` (`native.py` line 212). Plausible failure: cargo finds `rustc` through `PATH` unless `RUSTC` is set, so an implementer who sees "rustc not found" adds a `PATH` entry to `commands.json`; the Rust benchmarks then use whichever `rustc` that PATH finds first, and nothing records which. Closes it: the CLI refuses an extra-environment key that `child_env` already sets (`PATH` and the `HOST_ENV` names, `native.py` line 49; no new list), and the Rust entry sets `RUSTC` to `{rustc}`, as `rust/runner.py` line 318 does. Add the planted refusal to 4(b): an extra-environment `PATH`.

**[S2] No action may fetch.** The proposal promises "Builds run offline from tracked files". Two README lines that step 1 would read fetch from the network: Julia's `Pkg.Registry.add("General"); Pkg.instantiate()` (julia README line 13) and Rust's `cargo fetch --locked` (rust README line 34). The cargo run, test and benchmark lines carry `--locked` but not `--offline` (lines 12, 13, 22, 23), so a crate missing from the depot is downloaded. The plan does not say where the fetch lines go. Plausible failure: the Julia line becomes the first step of Julia's `run` (Julia has no build list), and every `--all run` and benchmark run reaches the network and takes the newest General registry. Closes it: step 1 says no action fetches; the two fetch lines and the Gson and JUnit downloads stay in the READMEs as one-time host setup; every Rust entry sets `CARGO_NET_OFFLINE=true` (as `rust/runner.py` line 317 does) or passes `--offline --locked`. A direct read at code review settles it.

**[S3] The built program has no placeholder, and the first-word rule will be bent to make room.** C, C++ and Fortran run `"$out/groundwater"` (c README lines 14 to 16, cpp 15 to 17, fortran 18 and 19). The rule "the first word must be a tool placeholder" refuses this, and the placeholder list has no name for it. The quick fix during implementation is to allow `{out}/...` as a first word, which admits any program under any `--out`. Closes it: one placeholder, `{app}`, for the build list's own output, allowed as a first word only in a language that has a build list. Also `{gson}` is a jar file, which `host_folder` refuses (line 201 requires a folder); resolve it with `build._jar` (line 122), which also hashes it and never fetches.

**[S4] The inside-checkout refusal needs the checkout's root.** `toolchain(..., root=...)` refuses a program under `root`. The plan does not say which root. If it is `--project` (`reference-model/c`), a program elsewhere in the Cairn checkout passes. Closes it: `root` is the Git top level of `--project`, and the planted tool in 4(b) sits inside the checkout but outside `--project`. `{python}` is `sys.executable` and is not checked; the plan states this exception.

**[S5] The benchmark's revision label can be wrong.** `--revision` defaults to `git rev-parse --short HEAD`. Two cases label medians with code they did not run. (a) A dirty tree: at the start of this session 11 files under `reference-model/` were uncommitted while plan (b)'s fixer worked. (b) A run repository: its HEAD is the run repository's own commit, not the Cairn model revision the README recipe records as `$model_revision`. The later benchmarking work reads these labels. Closes it: the default applies only in the Cairn source tree and appends `-dirty` when `git status --porcelain -- <project> reference-model/cases` is not empty; elsewhere `--revision` is required. This also settles Internal finding 7.

**Foundations**
1. **What already exists?** `child_env`, `HOST_ENV`, `build._jar`, `build._sdk` and the Rust runner's fixed cargo environment cover S1 to S3; nothing new is needed.
2. **Is the arc complete?** On the security side, yes with S1 to S5. The verifier's `git archive` list (line 54) must add `reference-model/commands.json` as well as the CLI; step 3 names only "the CLI file".
3. **Is there a simpler set of changes?** No. Each finding is one sentence of plan text, one refusal or one placeholder.

**Briefing for the Maintainer.** S1 is a choice: either the CLI refuses an environment key that overrides PATH, or the plan only rewords its claim and the toolchain behind each benchmark rests on review of `commands.json` edits. S2 keeps a promise the proposal already made; declining it means the CLI may download packages when a depot is incomplete. S3, S4 and S5 are one placeholder, one root and one label rule.

**Not checked.** No run on any host. I did not confirm that cargo fails without `RUSTC` under the child's PATH, that MATLAB and Rscript start under it, or how Julia behaves when a package is missing from the depot.


## Response -- plan author -- 2026-12-09

Plan review: 1 settled by the Maintainer's word (`test` runs through the graph, which owns Java's JUnit and Gson settings). 2 `{sdk}` and the file-list form. 3 settled by Security S1. 4 only the `commands.json` beside the CLI. 5 `--all` continues, reports, exits non-zero. 6 imports `build.py`'s defaults and resolves only named tools. 7 `--revision` required outside the Cairn tree. 8 flags come from `build._FLAGS`, so there is one table. 9 start after (b)'s fixer releases its claims. 10 cut to about 1,000 words. 11 stated in Shown working. Security: S1 to S5 as the Review names them; the `git archive` gap is closed because the CLI exports and ships no CLI files. Maintainer directions on the modeling folder and the stores are in the work, not findings.

## Code review -- <reviewer> -- <YYYY-MM-DD>

## Implementation closeout -- <agent> -- <YYYY-MM-DD>

## Plan costs

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| Plan total | unknown | unknown | unknown | unknown | unknown | unknown |
