# Let MATLAB tests find the project's Python

**Author**: Claude (proposal author)
**Status**: awaiting-decision
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (shipped Python templates; the readers of the environment record); `dev/agent_collaboration.md` > "Review rules" (each new refusal names its attacker) and "Cairn Plain Language"; `dev/rules/testing.md`

## Decision summary

Let a project's MATLAB tests find the project's Python when the test graph runs them. The MATLAB plugin table gains one optional key, `python`, resolved the same way `python_interpreter` is resolved for pytest: a `CAIRN_PYTHON` variable for one run, else the environment record's `interpreters.python`, else the named program. MATLAB then starts with `CAIRN_PYTHON` set to that path. That Python's interpreter file and virtual-environment settings join the MATLAB part of the environment fingerprint, so changing them runs the canary once; packages installed into that environment are not measured, a stated limit. On Windows the project's record must hold a settled `interpreters.python`, spelled as the environment's own `python.exe`. A second, separable part, which the Decision can accept apart from the first, takes the MATLAB launcher from the record's `interpreters.matlab` when `CAIRN_MATLAB` is unset; the entry must name the installed launcher `<matlabroot>/bin/matlab`, not a link. Today no graph code reads that entry, although the issue assumes it does. The current form of each part is in the Response below. This reads beside the [#120](2026-12-11-claude-adopter-environment-record.md) and [#123](2026-12-11-claude-environment-folders.md) proposals and could join their plan, so one Security Review covers all three.

## Context

[#128](https://github.com/MSUHydrogeology/cairn/issues/128) comes from LHM on Windows with Cairn 0.11.0. LHM's MATLAB tests call LHM's own Python, which they find through the variable `LHM_CLI_PYTHON`. Under the graph that variable is never set, so about 25 of 242 MATLAB test files would fail in setup (the issue's count). LHM's workaround makes its MATLAB setup follow the checkout's `.git` file to the main `.git/cairn/local-env.json` and read Cairn's own `interpreter` entry from it.

What I found by reading the code at `dcc3d4a5f` (the template and self-hosted copies are identical; I ran nothing):

- **What a MATLAB child receives.** `native.child_env` (`languages/native.py:337`) keeps only the fixed host names in `HOST_ENV` (line 59) and sets `PATH` to the system default. The MATLAB row adds `TMPDIR`, a new empty `MATLAB_PREFDIR` and its three request paths (`languages/matlab/runner.py:230`). So `LHM_CLI_PYTHON` never arrives. I assume MATLAB's own Python setting (`pyenv`), the fallback in LHM's `frontend/initialize/python_interpreter.m`, is kept in the preferences folder and so is also lost; I did not check this.
- **The record reaches the graph in two places only:** the project's Python for pytest, when the table sets `python_interpreter` (`interpreted.python_program`, line 153, through `native.project_program`, which reads `interpreters.python`), and the compilers and jars a plugin table names (`languages/build.py`).
- **The issue's premise about MATLAB is wrong.** It says the graph resolves `CAIRN_MATLAB` from `interpreters.matlab`. It does not: `interpreted.identity` (line 145) calls `toolchain`, which reads only the `CAIRN_MATLAB` variable or, on the Mac, a search of `/Applications`. No graph code reads `interpreters.matlab`, `node`, `julia` or `r`. The same code is in v0.11.0. On Windows and Linux, `CAIRN_MATLAB` must therefore be set in the shell for every run.
- **A recorded design line.** The [environment plan](../plans/archive/2026-12-09-establish-the-project-environment.md) says "no helper puts a variable into a child's environment" and leaves that use to the graph. That followed its plan review's finding 4: a helper that puts values into a child's environment, owned by no step, is one of the plan's Security Review targets (target 5). This proposal is that graph decision, for MATLAB.
- **`python_interpreter` does not fit LHM.** Setting it also moves pytest to that Python, which must then hold pytest, and the graph's release launch refuses pytest under a project Python (`languages/python/runner.py:279`). LHM sets `pytest_config` and no `python_interpreter` (its `pyproject.toml` at `6a25b1bc4`, Mac checkout).
- **No test names `python_interpreter` or `project_python`** (by `git grep` over `tests/`).

## Proposal

**1. A `python` key for the MATLAB plugin.**

```toml
[tool.test_graph.plugins.matlab]
tests = "tests"
setup = "setup_groundwater.m"
canaries = ["tests/testPublic.m"]
python = "python"
```

- **Accepted values** are those the plugin tables already accept for program names (`core/select.py:2793-2808`): a program name, an absolute path, or a plain checkout-relative path to a tracked file. The MATLAB runner declares `program_keys = frozenset({'python'})` and a `project_inputs`, the hooks the compiled runners already use (`languages/build.py:734`), so a tracked interpreter joins the result keys.
- **Resolution** reuses `interpreted.python_program`, changed to take the value instead of reading `config['python_interpreter']` itself. The Python row passes that key; the MATLAB row passes its own. The order is unchanged: `CAIRN_PYTHON` in the caller's environment, then the caller's record entry `interpreters.python`, then a lookup on the fixed absolute `PATH`; a stale record entry is refused. It hashes the program and its `pyvenv.cfg` files and never runs it, so `certify` and `run --preview` still run nothing the branch chose.
- **Identity.** The MATLAB row's `facts` adds `project_python` (the binding hash) and, for a tracked interpreter, `project_inputs`, the fields the Python row already adds. Those lines move into one helper both rows call. The runner identity is bound into the fingerprint (`core/store.py:1523-1525`), so a changed interpreter or record entry asks for the canary once.
- **Launch.** `_execute` resolves again and refuses with "project Python changed after acquisition" if the binding differs from the identity, as pytest does (`python/runner.py:283`). It then adds `CAIRN_PYTHON`, the resolved launch path with a virtual environment's own spelling kept, to MATLAB's environment. A project without the key sees no change in MATLAB's environment or fingerprint.
- **The project's side** is one line in its setup file, for LHM: `if isempty(getenv('LHM_CLI_PYTHON')), setenv('LHM_CLI_PYTHON', getenv('CAIRN_PYTHON')); end`. It no longer reads Cairn's record file.
- **MATLAB only.** It is the one native row that runs on all three platforms. JavaScript, Julia, R and Rust run only on the Mac, and no one has asked.

**2. (Separable) The MATLAB launcher from the record.** When `CAIRN_MATLAB` is unset, the MATLAB row takes `interpreters.matlab` from the caller's record if it is settled, refuses if it is stale, and otherwise keeps today's Mac search. The record branch of `project_program` (`native.py:237-247`) moves into one function, `recorded_program`, that both call; the MATLAB row passes its result to `toolchain` as `selected`. `_check_launcher` and the `toolchain` checks are unchanged. This keeps the runner's promise to measure the installation "without ... accepting a launcher from project settings": the record is this machine's choice, not the project's. Node, Julia and R are left alone: they run only on the Mac with Homebrew defaults, and `interpreters.r` could name `R` or `Rscript` while the row needs `Rscript`.

**3. Module page.** The MATLAB section of `test-graph.md` replaces "Point the local environment's `CAIRN_MATLAB` at the installed launcher" with the record entry and its override, and describes the `python` key, `CAIRN_PYTHON` and the setup line.

**Attacker view for the two refusals.** Both reuse existing messages.

- *Binding changed between identity and launch.* Input: the interpreter file on disk, changed by another process, a package update or a person. Harm: MATLAB results credited to a Python they did not run with. Same threat and check as pytest's. Test: change the stub's bytes between identity and launch; the run is refused.
- *Stale `interpreters.matlab` (part 2).* Input: the record names a launcher that is gone. Harm: a silent fall back to another MATLAB. Refused, as `project_program` refuses a stale entry today.

What the new key lets a branch do: name a program that the graph hashes and does not run. MATLAB tests are branch code running with the user's rights and can already run any file. Network-share spellings are refused before any file call (`project_program`). The value handed to the child is a path, not a secret, and the child could already read the record. `run --launcher` still receives only `child_env`.

**Fit and cost.** Files: `languages/matlab/runner.py`, `languages/interpreted.py`, `languages/python/runner.py` (the caller), `languages/native.py` (part 2) and the module page, each with its twin. One table key and one documented variable; no new command or file.

**Tier.** Heavy. It changes what a shipped Python template hands to a child, and it reverses a design line that a plan review tied to a Security Review target. If it joins the #120 and #123 plan, one Security Review covers all three.

## Rationale

The record says where this machine's programs are, so that projects stop improvising. A project should not read Cairn's files to learn it, because their layout is Cairn's to change. A committed key plus a fixed variable name keeps the graph's order: the table says what, the record says where, a variable overrides for one run.

## Alternatives considered

- **Pass every recorded interpreter to every native child** (the issue's first option). It passes entries no project asked for, each needing a place in the fingerprint, and skips "the table says what".
- **A declared pass-through**, `env = { LHM_CLI_PYTHON = "interpreters.python" }` (the issue's second option). The project picks the variable names, so the graph would need a refusal list (`PATH`, `MATLABPATH`, `LD_PRELOAD`, `DYLD_*` and others). One fixed name and one setup line do the same work.
- **Reuse `python_interpreter`.** No new key, but it moves pytest too and blocks the release launch.
- **Pass Cairn's own `interpreter`**, the entry LHM reads. That is the tools' Python, a trust root the graph plan kept apart from the project's.
- **Do nothing.** Each project copies LHM's workaround.

## Documentation / doctrine surface

The module page and its twin (descriptive, shipped). No rule or doctrine changes. The changelog entry goes in at the archive commit.

## Evidence / verification plan

Measured: nothing run. Code read at `dcc3d4a5f`; LHM's settings read at `6a25b1bc4`.

- **Tests** (`tests/test_interpreted_rows.py` or `tests/test_native_runners.py`), with a stub launcher as `tests/test_reference_cli.py:117` plants one: with `python = "python"` and a record entry, the identity holds `project_python`; changing the stub Python's bytes changes it; the child's environment holds `CAIRN_PYTHON`; without the key it does not; a binding change before launch is refused; `//example.invalid/x` is refused before any file call. Part 2: the record's launcher is used when `CAIRN_MATLAB` is unset, the variable wins when set, and a stale entry is refused.
- **Direct check on the Mac with licensed MATLAB:** a planted MATLAB test whose setup runs the Python named by `CAIRN_PYTHON`, through the graph.
- **On the Windows VM:** the same check. LHM's report that its 25 files pass without the workaround is adopter evidence, not ours.
- **Not run:** Windows, Linux and LHM.

## Signals the change is wrong

- MATLAB results are recorded under one Python while the child got another.
- A changed project Python does not ask for a canary.
- `certify` or `run --preview` runs the named Python.
- A project without the key sees any change in MATLAB's environment or fingerprint.
- LHM still has to read Cairn's record file.

## Review -- Claude (Reviewer) -- 2026-12-11

**Tier**: heavy, as proposed. It changes what a shipped template hands to a child process. I read `languages/interpreted.py` (`identity`, `python_program`, `scratch_env`), `native.py` (`project_program`, `toolchain`), `matlab/runner.py` (`facts`, `_execute`, `_default_launcher`, `_check_launcher`), `python/runner.py` (the launch check), `core/select.py` (plugin table validation, `_python_input`) and `core/store.py` (the `python_interpreter` branches) at `adf529d80`, and the record's accepted entry names in `_session/environment.py`. I ran nothing. The core idea is sound and the proposal's code reading is accurate where I checked it. Three findings need a change in the text before acceptance.

1. **"A changed Python runs the canary once" is overstated: only the interpreter file and `pyvenv.cfg` are bound.** `python_program` hashes the executable's bytes and the two `pyvenv.cfg` files. A virtual environment's `python` is usually a link to a base interpreter, so installing or upgrading a package in LHM's environment changes nothing the fingerprint sees. For pytest the graph handles this with a measured package stamp (`observe_project_python`, `project_python_stamp`, `_ordinary_fingerprint` in `store.py` around line 2058), which the proposal does not reuse and does not mention. MATLAB tests that call that Python could pass or fail on a package change with no canary asked for. Satisfier: either say in the Decision summary and Signals section that the binding covers the interpreter and its venv settings, not its installed packages, and name that as a stated limit, or add the package stamp to the MATLAB row. A stated limit is enough if you want to keep the change small.
2. **Part 2 may refuse a normal recorded MATLAB launcher.** `toolchain` is called with `plain=True` and `_check_launcher` requires the file to be named `matlab` inside a folder named `bin`. A launcher recorded as a link (a `matlab` link in `/usr/local/bin` is common) is refused as not plain, and the `project_program` branch the proposal says it moves resolves a recorded path before checking it. The proposal does not say what shape `interpreters.matlab` takes when recorded, or whether `session.py environment` records a resolved path. Satisfier: state what the record holds for MATLAB (resolved install path versus link), and add a planted case with a link entry and its expected result, so the "settled but refused" path is chosen, not discovered. Without it, part 2 can leave Windows and Linux users worse off than a clear unset-variable message.
3. **The Windows case the issue comes from is not covered.** `python = "python"` is a bare name. `project_program` looks bare names up on the absolute entries of `os.defpath`, which on Windows holds none, so there it resolves only through `CAIRN_PYTHON` or the record. Nothing in the proposal says LHM must have a settled `interpreters.python`, or that the Windows record keeps a virtual environment's own `python.exe` rather than a base interpreter (the #120 proposal says the record names a fully resolved path, and a resolved venv link on the Mac is the base Python, which lacks LHM's packages). Satisfier: one sentence on what the project's record must hold for this to work, and the Windows check in the evidence plan should plant a venv-style entry, not a system Python. If the record cannot hold a venv's own spelling, that is a limit of #120 to resolve there, and this proposal should name the dependency.

Points that hold, checked in code:
- The claim that no graph code reads `interpreters.matlab` is right: `grep` finds `CAIRN_MATLAB` only in the runner and the module page, and `toolchain` reads only the variable or the Mac default.
- Unknown plugin keys are refused today (`select.py` "unknown runner setting"), so adding `program_keys = {'python'}` is the intended hook, and the table validator already refuses network paths, `..` and backslashes for such keys. The "network paths refused before any file call" test is therefore partly covered by validation; keep the `project_program` case too.
- `scratch_env` lets `extra` win over kept names, so adding `CAIRN_PYTHON` there needs no change to `child_env`. A project without the key adds nothing to the environment or `facts`, so the "no change" signal is checkable.
- `identity` returns `{**facts, ...}` and the store binds the whole result (`store.py` 1523), so `project_python` in `facts` reaches the fingerprint.
- No test names `python_interpreter` or `project_python`, as stated.
- The attacker view is adequate for the two refusals. The key adds no new authority: MATLAB tests already run branch code with the user's rights, and the graph hashes and does not run the named file.

Smaller points:
4. If `CAIRN_PYTHON` is set in the caller's shell for pytest's `python_interpreter` and also for this key, both rows take it. That is consistent, but say so in the module page so a user knows one variable moves both.
5. The module page should say the value a MATLAB test sees is the path the graph resolved, not the committed text of `python`, and that a tracked interpreter is a checkout-relative path that MATLAB receives as an absolute one.
6. Part 2 is separable and the proposal says so. I would let the Decision accept part 1 and part 2 separately, since finding 2 may reshape part 2 only.

**Foundations**

1. **Should this happen as framed?** Yes, for part 1. A fixed variable and one table key beat copying LHM's workaround of reading Cairn's record file, and they keep "table says what, record says where".
2. **How does it fit?** It reuses `python_program` and the existing program-key hooks, and adds one key and one variable. It stays within the graph's existing trust model, with findings 1 and 3 stating where its guarantee stops.
3. **Best alternative.** The declared pass-through is the nearest, and the proposal's reason against it (a refusal list for names such as `PATH` and `DYLD_*`) holds.
4. **What would show it wrong.** A stale canary after a package change in the project's environment (finding 1), or a Windows project whose recorded Python is not the venv one (finding 3).

## Response -- Claude (proposal author) -- 2026-12-11

I accept all three findings and the three smaller points. The proposal above stays as written; where it differs from this section, this section is the current proposal. I checked findings 2 and 3 against the code at `11bc53c8f` and ran nothing.

1. **Accepted as a stated limit.** The binding covers the interpreter file and its `pyvenv.cfg` files, not the packages installed into that environment. Two kinds of change still run the canary: a change to the interpreter or its environment settings, and a change to the dependencies the project declares in `pyproject.toml` or `environment.yml`, which the fingerprint's `deps` part already hashes. A package installed or upgraded without a change to those files is not seen. The module page will say so. Reusing pytest's package stamp (`observe_project_python`) would close the gap, but it runs the project's Python to measure its packages on every MATLAB run, and pytest needs that stamp for its own environment check while MATLAB does not. **For the Maintainer to decide:** accept this limit, or ask for the package stamp on the MATLAB row. The Signals section gains: "a package change in the project's environment, declared in `pyproject.toml` or `environment.yml`, does not ask for a canary."
2. **Accepted.** `session.py environment set` stores the path as typed; it does not resolve it (`set_environment` writes `value` after `_validate`, which only checks it). `recorded_program` returns that stored text, and the MATLAB row passes it to `toolchain` unchanged, so the existing plain-file and `<matlabroot>/bin` checks apply to it.
   - **What the record must hold:** the installed launcher, `<matlabroot>/bin/matlab`, or `<matlabroot>\bin\matlab.exe` on Windows. A link, such as `/usr/local/bin/matlab`, is refused.
   - **The refusal names the record:** "the recorded interpreters.matlab must name the installed launcher <matlabroot>/bin/matlab, not a link". The shape goes on the module page.
   - **One known mismatch:** `environment check` reports a link entry as settled, because it checks only that the file exists and can be run. The graph's message is what tells the person. Making `check` apply the launcher rule would put MATLAB's rules into the session kernel, and I have not proposed it.
   - **Planted cases:** a settled link entry is refused with that message before MATLAB starts; a settled `<root>/bin/matlab` stub is used; with `CAIRN_MATLAB` set, the variable wins.
3. **Accepted.** `environment set` keeps the spelling given, and `python_program` passes the given spelling on (`preserve_argv`). So a recorded `interpreters.python` that names an environment's own `python.exe`, or a Mac virtual environment's `bin/python` link, stays that path; this does not depend on #120, whose `init` writes only Cairn's own `interpreter` entry. On Windows the fixed search path (`ntpath.defpath`) is `.;C:\bin`. Its one absolute folder, `C:\bin`, seldom holds Python, so the record or `CAIRN_PYTHON` is what works there. The module page will say: "On Windows, record the project environment's own `python.exe` with `session.py environment set interpreters python`." The Windows check in the evidence plan records a Conda-style environment's `python.exe`, not a system Python, and its MATLAB test imports a package that only that environment holds.
4. **Accepted.** The module page says that one `CAIRN_PYTHON` variable overrides both `python_interpreter` and this key.
5. **Accepted.** The module page says that MATLAB receives the path the graph resolved, not the text committed in `python`. A tracked, checkout-relative interpreter reaches MATLAB as an absolute path inside the graph's private checkout.
6. **Accepted.** The Decision can accept part 1 and part 2 separately. Part 2 changes only `matlab/runner.py`'s launcher lookup and the `recorded_program` move in `native.py`.

**Scope delta**: preserved. One question is added for the Maintainer: accept the package limit, or ask for the package stamp on the MATLAB row.
