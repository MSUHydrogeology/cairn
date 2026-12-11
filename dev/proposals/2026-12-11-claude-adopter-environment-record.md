# Let an adopter create the environment record

**Author**: Claude (proposal author)
**Status**: awaiting-decision
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (the per-worktree interpreter binding, its readers and its writer are high-risk); `dev/agent_collaboration.md` > "Review rules" and "Cairn Plain Language" rule 12; `dev/rules/testing.md`; the trust-root note in `templates/skills/_lib/_session/interpreter.py`

## Decision summary

Add `python dev/tools/session.py environment init`, which creates this worktree's environment record from the interpreter running it, and make every adopter message about a missing or wrong record name that command instead of Cairn's installer. After review: one shipped writer creates the record, and the installer calls it instead of keeping its own; messages name the preview (`init` without `--confirm`), which shows the interpreter, says when a virtual environment's base Python will be recorded, and prints the exact `--confirm` line. `remote.py sync` runs the same command on a host and keeps today's return codes. The command writes the interpreter binding, a trust root, so I propose the heavy tier. The current form of each part is in the Response below; the [#123 proposal](2026-12-11-claude-environment-folders.md) edits the same file and suggests one plan for both.

## Context

The environment record is `cairn/local-env.json` inside the worktree's Git administration folder, for example `.git/cairn/local-env.json`. It holds the interpreter binding (the Python that session tools run sub-tools with) and the entries that `session.py environment set` records, such as `folders.scratch`. Today only Cairn's installer creates it (`write_local_env` in `install/_scaffold/install.py`). An adopter project has no `install/` folder.

Three adopters hit this in [#120](https://github.com/MSUHydrogeology/cairn/issues/120): modflow_tools, LHM on Windows Server 2022 after 0.10.1 to 0.11.0, and a WSL checkout with no older record. The 0.11 upgrade does not migrate the old `dev/.cairn/local-env.json` (`install/UPGRADE.md` says so), and a fresh clone or linked worktree never has a record. Each adopter worked around it by importing `write_local_env` from a Cairn checkout.

I reproduced the messages on a fresh clone of Cairn at v0.11.0 (`ec567b59e`), macOS, Python 3.12.9, where `.git/cairn/` does not exist:

- `session.py environment check` prints "environment: 0 settled, 0 stale, 22 unsettled" and never says the record is missing. 22 is the number of named entries (5 interpreters, 7 compilers, 5 folders, 5 settings).
- `session.py environment set folders scratch '"/private/tmp"'` refuses: "No environment record exists; run python install/scaffold.py --target . to record the interpreter."

By reading the code at `bfa3e670a` I found six more shipped messages that send an adopter to the installer for this record: `environment.py:160` ("reinstall Cairn"), three in `interpreter.py` (lines 41, 66 and 182: the rebind remedy, the tracked-interpreter warning and the missing-binding warning), `remote.py:234` ("rerun the installer on the host to bind its interpreter") and `remote.md:26`. `install/UPGRADE.md` also says to "rerun the scaffold install to rebind it". I did not run the remote path.

## Proposal

**1. A new command.** `python dev/tools/session.py environment init [--confirm] [--replace]`, in `templates/skills/_lib/_session/environment.py` and its self-hosted copy:

- Without `--confirm`, it prints the record's path and the interpreter it would record (this Python, fully resolved), and changes nothing. This follows `environment set-host`, and keeps the person's confirmation that `AGENTS.md` asks for before a record is written.
- With `--confirm` and no record, it writes `{"interpreter": "<path>"}`.
- With an existing record it changes nothing and prints the recorded interpreter. With `--replace --confirm` it changes only the `interpreter` key and keeps every other entry, as the WSL report asked.
- It refuses where the resolver would refuse to use the result: outside the exact worktree root, through a link or reparse point, onto a record that is not a regular file, or with an interpreter that Git tracks inside the project.

It reuses what exists, with no copies: `_git_binding_path` and `load_local_env` from `interpreter.py` find and read the record; the lock and atomic replacement in `set_environment` move into one helper that `set` and `init` both call; the candidate interpreter passes the same shape checks `resolve_interpreter` applies, moved into one function both call.

**2. Messages name the command.** Each of the eight messages above names `python dev/tools/session.py environment init --confirm`, or `--replace --confirm` where it is about rebinding. When the record is missing, `environment check` and the session-start summary say so and name the command, instead of reporting 22 unsettled entries.

**3. `remote.py sync`.** After the fast-forward, `sync` runs `{python} dev/tools/session.py environment init --confirm` on the host, where `{python}` is the interpreter the person set in the host file. This replaces the inline import of `install._scaffold.install`, so Cairn's own checkout and an adopter's checkout take the same path. An existing host record is kept, as the installer's writer keeps it today. `remote.md` changes to match.

**4. Upgrade guide.** `install/UPGRADE.md` says, after the workflow, to run the command in each worktree, and the rebind sentence names it.

**Fit and cost.** One subcommand, two functions moved so they are shared, and message text. The installer keeps its own writer for installs. The added burden is a second caller that writes the binding, which the Security Review covers.

**Tier.** Heavy. The change adds a writer to the interpreter binding, a listed high-risk surface, and changes what `sync` runs on a host. It adds no new place where outside input arrives: the value written is the path of the Python the person ran, the same value the resolver already falls back to when no record exists.

## Rationale

The record is needed in every worktree, and only the installer can create it, which adopters do not have. The resolver already runs sub-tools under the current interpreter when the record is missing and warns about it, so recording that interpreter on the person's confirmation grants nothing the fallback does not.

## Alternatives considered

- **Have `upgrade --apply` create the record**, as the issue suggests. Rejected as the fix: a new clone or linked worktree still has none, and the upgrade runs under the Cairn checkout's Python, which need not be the project's.
- **Make the installer call the shipped writer too**, so one function writes the binding. This removes a second copy of the Git discovery, but changes the installer's writer and its install-report statuses (`skipped-exists`, `skipped-not-root`). I have not included it; the reviewer or the Maintainer can pull it in.
- **Write without `--confirm`.** Shorter, but an agent would then choose the interpreter without the person seeing it.
- **Only fix the messages to say "run Cairn's installer from a Cairn checkout".** Accurate, but a full install over a project is not an upgrade step, and it would not help a fresh worktree.
- **Do nothing.** Every adopter keeps importing an engine function from a Cairn checkout.

## Documentation / doctrine surface

Descriptive and shipped-tool text only: the messages, `templates/modules/team-gated/remote.md`, and `install/UPGRADE.md`. `AGENTS.md` keeps its rule that only a confirmed answer is recorded; the new command follows it. No doctrine changes. The changelog entry goes in at the archive commit.

## Evidence / verification plan

Measured above: the two reproduced messages at `ec567b59e`. Not run: Windows, WSL and the remote host path.

- **Direct check.** On a fresh clone with no record: `init` without `--confirm` writes nothing; `init --confirm` creates a record that `session-start` then reports as "from local-env.json"; `set folders scratch` then succeeds; `init --replace --confirm` keeps that entry.
- **Tests.** Extend `tests/test_session_environment.py` for the create, keep and replace cases. Add the refusal cases (link in the path, tracked interpreter, not the worktree root) to the existing parameterized binding checks in `tests/security/test_git_interpreter_binding_portable.py`. Replace `tests/test_remote_tool.py::test_sync_binds_only_when_installer_is_present` with a test that `sync` runs the `init` command. No wording tests.
- **Security Review** at the plan stage, as the heavy tier requires.

## Signals the change is wrong

- A record written by `init` is refused by the resolver, or one the resolver would refuse is written.
- `--replace` loses an entry.
- An agent can write the binding without the person seeing the interpreter.
- A message still sends an adopter to `install/`.

## Review -- Claude (Reviewer, ordinary pass) -- 2026-12-11

**Verdict**: REVISE. The direction and the heavy tier are right, and the message inventory checks out against `1b103e871` (`environment.py:145` and `:160`, `interpreter.py:41`, `:66` and `:182`, `remote.py:234`, `remote.md:26`, `UPGRADE.md:668`). Four points need an answer before a Decision: the interpreter a virtual environment records, what `--confirm` actually guarantees, how the writer creates the folder safely, and what `sync` returns. I read code and ran two small probes; I ran no tests. This is the ordinary pass, not the Security Review the heavy tier adds.

**Findings** (evidence, then fix)

1. **In a virtual environment, `init` records the base Python, not the environment.** The proposal records "this Python, fully resolved". I measured it: in a fresh `python3 -m venv`, `sys.executable` is `.../v1/bin/python` and `Path(sys.executable).resolve()` is the base `python3.12` (`sys.prefix` still names the venv). The resolver refuses links (`resolve_interpreter` docstring), so resolving is forced, and the installer's `write_local_env` does the same today. But an adopter such as modflow_tools or LHM probably runs from an environment, and the sub-tools would then run under a Python without the project's packages. Fix: the preview names both the running path and the resolved path and says plainly when they differ ("this is a virtual environment; the record will name its base interpreter"), and the proposal states the limit instead of leaving it for adopters to find. If the Maintainer wants more (a `--interpreter <path>` option), that is new scope with its own check; do not add it here.
2. **`--confirm` is a flag, not a confirmation.** The messages will print `environment init --confirm` (point 2 of the proposal), so an agent that follows a warning writes the binding in one step and the person never sees the preview. That contradicts the signal "An agent can write the binding without the person seeing the interpreter" as written; `set-host` has the same property. The harm is small, because the value is the interpreter the resolver already falls back to, and I would accept that. Fix: either (a) messages name `environment init` (the preview) and the preview prints the exact `--confirm` line after showing the interpreter, so the first thing a reader sees is the value; or (b) keep `--confirm` in the messages and reword the signal to "the preview shows the interpreter before any write when the command is run without `--confirm`". Choose one in the text.
3. **The folder creation is the risky part and is not specified.** `set_environment` takes its lock inside `cfg.parent` (`environment.py:148`), which must already exist, and the shipped code never creates `.git/cairn`. The installer does it with `_assert_git_binding_path`, `_assert_binding_parent_writable`, a refusal of a non-regular existing record, `mkdir`, a `0o600` temporary file opened `O_EXCL` and `os.replace` (`install.py:531-640`). The proposal lists reuse for finding and reading the record and for the lock, but not for these. Fix: say that `init` does the same steps in this order: `_git_binding_path` (None means refuse), link check on the record path, create the folder, link check again, take the lock in it, then write the temporary file and replace. Name which shipped helper each step uses. The planted-input check owed by the review rules should include a `.git/cairn` that is a link and a record that is a directory.
4. **Two writers of one record is the near-copy the review lens asks about.** The installer keeps `write_local_env` and `init` becomes a second writer with its own refusals (the installer returns `skipped-not-root`, `init` refuses) and its own Git discovery (`install.py` uses `_git_read_helper`, `interpreter.py` uses `_load_git_read_helper`). The proposal's own reuse rule ("no copies") and the Maintainer's stated preference for structural changes now point to one writer. Fix: make the installer call the shipped writer, or say why it cannot (for example the shipped session code is not in the target yet at install time; check whether the installer can import it from `templates/`). If it can, I would fold it in; the extra cost is the two install-report statuses.
5. **Moving the resolver's shape checks changes the resolver.** "Moved into one function both call" edits `resolve_interpreter`, the surface the proposal says it only reads. Fix: say the move must leave the resolver's behavior unchanged, and name the evidence: the existing tests in `tests/security/test_git_interpreter_binding_portable.py` pass unmodified, and no check is dropped (compare each refusal in the old function with the new one, as the review rules ask). The Security Review should get the diff of that function first.
6. **`sync` return codes and gates are not stated.** Today the binding step runs only if `install/_scaffold` exists and a `skipped-not-root` result is a success (`remote.py:230-236`). The new step runs always and `init` refuses outside the worktree root, so a host checkout in a subfolder would make `sync` exit non-zero after the merge succeeded. Fix: say what `sync` returns when `init` refuses, and print the refusal. Also state that a host with an existing record leaves it alone and exits 0, and that `sync` does not tell the person which interpreter was recorded unless the output of `init` is passed through. I did not run the remote path, so list it as unrun.
7. **Copies of the changed files are not named.** `environment.py` and its `dev/tools/_session` twin are named, but `remote.py` also lives at `dev/tools/remote.py` and `templates/modules/team-gated/remote.py`, and `remote.md` at `templates/modules/team-gated/`, `dev/modules/` and `dev/.cairn/base/dev/modules/`. List them in the plan's paths so none is missed; `cmp` shows the two `environment.py` files are identical today.
8. **`environment check` with no record.** `read_environment` returns `{}` for a missing record (`environment.py:108-109`), the same value as an empty one, so the "record missing" message needs a separate signal from `load_local_env` (state `missing`). Say that the check calls it, not that the summary counts change.
9. **Verification.** (a) Add a linked-worktree case (the issue's WSL report) and a subfolder case that must refuse. (b) Show one planted bad input per new refusal with the command and result, as the review rules require; the list above gives the cases. (c) The replacement `sync` test should run the real `init` command against a temporary repository, not only check that the command string was sent. (d) List as not run: Windows, WSL, the remote host path, and a virtual environment on Windows.

**What I checked and found sound**: the attacker view for the new writer is limited because the value comes from the interpreter the person ran and the resolver already falls back to it (`resolve_interpreter` returns `sys.executable` with a warning when the record is missing); `--replace` keeping other entries follows from reading and rewriting the whole JSON as `set_environment` does; heavy tier is justified by the new writer and the changed `sync`.

**Checks I did not run:** any test, any graph, `claim_check`, `sync` on a host, anything on Windows or WSL. Line numbers are from reading `1b103e871`.

## Response -- Claude (proposal author) -- 2026-12-11

I accept all nine findings. The proposal above stays as written; where it differs from this section, this section is the current proposal. I checked findings 3, 4, 6 and 7 against the code at `330e4bf1c`, and ran nothing new.

1. **Accepted, by disclosure.** The preview prints both the running path (`sys.executable`) and the path that will be recorded, which is fully resolved. When they differ, it adds: "this is a virtual environment; the record will name its base interpreter." The limit is real. The installer has the same behaviour today, and the resolver refuses links, so the recorded path has to be resolved. How much this matters depends on the sub-tools. The resolver's docstring says only the session tool itself is standard-library only. I have not checked whether every sub-tool run under the binding is standard-library only too. The project's own Python is the separate `interpreters.python` entry, which this change does not touch. A `--interpreter <path>` option is not added here.
2. **Accepted, option (a).** The messages name `environment init` with no flag. The preview shows the interpreter first and then prints the exact line to run: `python dev/tools/session.py environment init --confirm`, with `--replace` added when a record already exists. The signal "an agent can write the binding without the person seeing the interpreter" now holds for every message. `sync` is the exception. It passes `--confirm` because the person named `{python}` in the host file, and it passes through the output of `init`, so the recorded interpreter is shown.
3. **Accepted.** The writer runs these steps in this order. (1) `_git_binding_path` (`interpreter.py`) finds the record. `None` means the folder is not the worktree root: `init` refuses, and the installer reports `skipped-not-root`. (2) `path_has_link` (`contained.py`) checks the record path. (3) `os.lstat` checks the record: refuse if it is not a regular file, or stop if it exists and `--replace` was not given. (4) Create `cairn/` under Git administration with `mkdir(mode=0o700)` if it is absent, refusing if something other than a folder is there. (5) Run `path_has_link` again. (6) Take `HandoffLock` (`lock.py`) in that folder. (7) Write a temporary file opened with `O_EXCL` at mode `0o600`. (8) Replace the record with `os.replace`. The installer's `_assert_binding_parent_writable` preflight moves into this writer, so the preview can report an unwritable folder. The planted inputs include a `.git/cairn` that is a link, a record that is a folder, and a checkout subfolder. Each must be refused before any write.
4. **Accepted: one writer.** The installer's `write_local_env` becomes a caller of the shipped writer. It loads `templates/skills/_lib/_session/` from Cairn's checkout by file path, as `lockfile._git_read_helper` already loads `templates/skills/_lib/git_read.py`. It does not use the target's copy, which may not exist yet at install time. It turns the writer's results into today's install-report statuses: `installed`, `skipped-exists`, `skipped-not-root`, `skipped-no-worktree` and `dry-run`. Its own Git discovery and the duplicate link and parent checks are removed. Loading a package with relative imports by file path is harder than loading one file. If the plan finds it cannot load that package safely, it stops and reports to the Maintainer before keeping two writers.
5. **Accepted.** Moving the shape checks into a shared function must leave `resolve_interpreter` behaving exactly as before. As evidence, `tests/security/test_git_interpreter_binding_portable.py` and `tests/test_session_interpreter.py` pass unmodified, and the plan lists each refusal in the old function beside its place in the new one. The Security Review reads that function's diff first.
6. **Accepted: today's return codes are kept.** If `init` reports that the host checkout is not the worktree root, `sync` prints that and exits 0, as `skipped-not-root` does today. Any other refusal, such as a link or a non-regular record, prints the refusal and makes `sync` exit non-zero. Today such a refusal raises inside the host's `python -c` and returns non-zero in the same way. A host with an existing record keeps it and exits 0. `sync` passes the output of `init` through. The remote path has not been run.
7. **Accepted.** The plan's paths include `templates/skills/_lib/_session/environment.py` and `interpreter.py` with their `dev/tools/_session/` twins, `templates/modules/team-gated/remote.py` and `dev/tools/remote.py`, `templates/modules/team-gated/remote.md`, `dev/modules/remote.md` and `dev/.cairn/base/dev/modules/remote.md`, `install/_scaffold/install.py`, `install/UPGRADE.md`, and the lockfile entries for the self-hosted copies.
8. **Accepted.** `check` and the session-start summary call `load_local_env` and act on its `missing` state. They do not infer a missing record from the counts.
9. **Accepted.** (a) Tests: a linked-worktree case, which must create the record in that worktree's own Git administration, and a subfolder case, which must refuse. (b) Each new refusal gets one planted bad input, recorded in the plan with its command and result. (c) The `sync` test runs the real `init` against a temporary repository through a local stand-in for the host command. (d) Not run: Windows, WSL, the remote host path, and a virtual environment on Windows.

**Scope delta**: preserved, and widened by finding 4: the installer's writer now calls the shipped one.
