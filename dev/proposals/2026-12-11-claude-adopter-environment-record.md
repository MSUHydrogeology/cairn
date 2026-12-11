# Let an adopter create the environment record

**Author**: Claude (proposal author)
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (the per-worktree interpreter binding, its readers and its writer are high-risk); `dev/agent_collaboration.md` > "Review rules" and "Cairn Plain Language" rule 12; `dev/rules/testing.md`; the trust-root note in `templates/skills/_lib/_session/interpreter.py`

## Decision summary

Add `python dev/tools/session.py environment init`, which creates this worktree's environment record from the interpreter running it, and make every adopter message about a missing or wrong record name that command instead of Cairn's installer. `remote.py sync` uses the same command on a host. The new command writes the interpreter binding, which is a trust root, so I propose the heavy tier.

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
