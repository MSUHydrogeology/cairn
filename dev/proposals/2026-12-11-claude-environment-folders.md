# Describe the environment folders and accept them on Windows

**Author**: Claude (proposal author)
**Status**: awaiting-review
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (shipped Python templates and the readers of the interpreter binding are high-risk); `dev/agent_collaboration.md` > "Review rules" (each new refusal names its attacker) and "Cairn Plain Language" rule 12; `dev/rules/testing.md`

## Decision summary

Accept folder values on Windows, and tell agents what each environment entry is for. On Windows today, every `folders` and `settings` value is refused, because the check refuses any `:`, and every Windows checkout path holds one. The check would refuse the character that separates entries in a path list on that system instead (`:` on macOS and Linux, `;` on Windows), and a `:` after the drive letter on Windows. It would also refuse a Windows network-share path before touching it. `session.py environment check` would print a one-line description and an example beside each unsettled folder and setting. This builds on the [#120 proposal](2026-12-11-claude-adopter-environment-record.md) and edits the same file, so I propose one plan for both if both are accepted.

## Context

[#123](https://github.com/MSUHydrogeology/cairn/issues/123) has three reports.

- **modflow_tools.** `environment check` lists `folders.code`, `run`, `packages`, `scratch` and `durable` as unsettled, and no Cairn page says what they are for. `AGENTS.md` asks the agent to propose an answer, which it cannot do without knowing what each folder is for.
- **LHM, Windows Server 2022.** Every folder value is refused with "Invalid folders entry scratch; check its shape and path".
- **WSL.** All five entries saved, but `folders.code` and `folders.packages` took guessing. That reporter asked Cairn to say that even `folders.code` must be outside the checkout. They also noted that "settled" means only that the folder exists.

What I found by reading the code at `330e4bf1c` (I ran nothing on Windows):

- **Every Windows value is refused.** In `templates/skills/_lib/_session/environment.py`, `_path` refuses a `folders` or `settings` value when `':' in value or ':' in str(root)`. A Windows checkout such as `F:\...` always holds `:`, so every value is refused, whatever it is. The test `tests/test_session_environment.py` already works around this: its comment says "The current folder policy refuses colons, including a Windows drive prefix", and on Windows it uses an interpreter entry instead.
- **Where the rule came from.** The [environment plan](../plans/archive/2026-12-09-establish-the-project-environment.md) copied it from the test graph's `host_folder` (`templates/modules/default-on/_test_graph/languages/native.py`). That function's docstring gives the reason: these folders go into path lists, where an empty entry expands to the user's defaults. The separator that matters is `os.pathsep`: `:` on macOS and Linux, `;` on Windows. `host_folder` has the same Windows defect for `CAIRN_CARGO_HOME` and `CAIRN_JULIA_DEPOT`. I have not checked whether Rust or Julia graph runs happen on Windows today.
- **No tool reads `folders` yet**, by a search of `dev/tools` and `templates`. Their meaning is therefore set only by what we write down. The source proposal says what they hold ("code and run folders, scratch and durable output", plus packages) but not what each one is for.
- **The refusal does not say why.** "check its shape and path" does not say which rule failed.

## Proposal

**1. One folder rule, correct on each system.** In `_path`, for `folders` and `settings`:

- Refuse `os.pathsep` in the value or in the checkout path. On macOS and Linux this is `:`, so today's behaviour there does not change.
- On Windows, also refuse `:` anywhere except straight after the drive letter, as in `F:\`. This blocks alternate data stream names such as `F:\x\y:stream`.
- On every system, refuse a value that starts with two slashes or backslashes, in either direction, including `\\?\` and `\\.\`. This check runs before any resolve or stat call, using the rule the graph's `toolchain` already applies to programs.

The other checks stay: absolute path, no `..`, no control character, outside the checkout, and not the filesystem root or the home folder. A drive-less value such as `/f/Users/...` is still refused on Windows because it is not absolute, and the message says to use a drive path. `host_folder` calls this same rule through `select.session_kernel()`, which the graph already uses to read the record, so one rule serves both.

**Attacker view for the network-share refusal** (it is a new refusal in a shipped reader). Today, on Windows, interpreter and compiler paths are resolved at every session start, and once fix 1 lands folder values will be too. Resolving `\\host\share\x` connects to that host over Windows file sharing and answers its login challenge with a response derived from the user's password. The value comes from the record in Git administration, which `install/SAFETY.md` already treats as trusted, or from an agent that has been misled into running `set`. The harm is that credential response going to another host. The evidence is the same case the graph plan's Security Review accepted for programs. Its planted check, a value of `//example.invalid/share/x` refused before any file call, runs on macOS too.

**2. Say why a value is refused.** The refusal names the failed rule without printing the value: "not an absolute path", "inside the checkout", "contains the path-list separator", "a network-share path", "the filesystem root or home folder", or "parent-folder step (`..`)".

**3. Describe each entry where the agent proposes it.** One table beside `_NAMES` in `environment.py` holds a line for each folder and each setting. `environment check` prints that line after each unsettled entry. When the record is missing, `check` first names `environment init` (from #120), then lists the entries with these lines. Proposed lines (the Maintainer may reword them):

| Entry | What it is for | Example |
|---|---|---|
| `folders.code` | The folder that holds this project's checkouts and the other code repositories it uses. It must be outside this checkout. | `/home/ana/code`, `F:\code` |
| `folders.run` | Where model runs read their inputs and write their working files. | `/data/ana/runs/modflow` |
| `folders.packages` | Where the project's own package environments live: virtual environments, Conda environments, Julia depots and R libraries. It is not a download cache. | `/home/ana/envs` |
| `folders.scratch` | Temporary files that anyone may delete at any time. | `/scratch/ana/modflow` |
| `folders.durable` | Outputs to keep: results, figures and archives. | `/data/ana/results/modflow` |
| `settings.CAIRN_JUNIT` | The JUnit jar used by the Java tests. | `/opt/junit/junit-platform-console-standalone.jar` |
| `settings.CAIRN_GSON` | The Gson jar used by the Java tests. | `/home/ana/.local/share/gson/gson.jar` |
| `settings.CAIRN_JULIA_DEPOT` | The Julia depot used by the Julia tests. | `/home/ana/envs/julia-depot` |
| `settings.CAIRN_R_LIBRARY` | The R library used by the R tests. | `/home/ana/envs/r-library` |
| `settings.CAIRN_CARGO_HOME` | Cargo's home used by the Rust tests. | `/home/ana/envs/cargo` |

The examples in the code are generic, as above, and never read from the machine. After the list, `check` prints one sentence: "settled means the path exists; it does not show the choice is right." I leave interpreters and compilers out, because their names already say what they are.

**Fit and cost.** These are three small changes in `environment.py` and one call in `native.py`, each with its template twin. The cost to keep is the ten description lines. No new file and no new command.

**Tier.** Heavy. The change alters what a shipped reader accepts (Windows folder values) and adds a refusal (network-share paths).

## Rationale

The record exists so that agents stop improvising where things go. They can only propose a folder if they know what it is for. On Windows they can record nothing at all. The path-list reason behind the `:` rule applies to `os.pathsep`, not to `:` on every system.

## Alternatives considered

- **Fix the Windows refusal alone, as a defect.** The board row suggests this. A cheap defect fix may not change a high-risk surface, and `environment.py` is a shipped Python template. It also changes what the reader accepts.
- **A documentation page for the entries.** Adopters get no `docs/`, and a page would be a second copy of the table that could drift from the code. Printing the line beside the unsettled entry puts it where the agent needs it.
- **Drop the separator rule for `folders`**, since no tool puts folders in a path list today. Rejected: `settings` values do go into path lists, and one rule for both is simpler to keep.
- **Do nothing.** Windows adopters cannot record folders, and every agent keeps guessing.

## Documentation / doctrine surface

Shipped code text only: the refusal messages and the description table. No rule or doctrine changes. The test-graph module page already says the record supplies the `CAIRN_*` settings, and I would leave it unchanged. The changelog entry goes in at the archive commit.

## Evidence / verification plan

Measured: nothing on Windows. The Windows defect is shown by reading `_path` and by the existing test's own comment. The plan should run the checks below on the Windows VM named in `dev/rules/development-environment.md`.

- **Direct check on Windows.** `environment set folders scratch "\"F:\\...\\temp\""` records the value, and `check` reports it as settled.
- **Tests.** Remove the Windows workaround from `tests/test_session_environment.py::test_record_updates_preserve_existing_entries_and_hard_links` so the test uses `folders.code` on every system. Add one parameterized refusal case for `os.pathsep`, a non-drive `:` on Windows, and `//example.invalid/share/x` refused before any file call. That case runs on macOS. No tests that pin wording.
- **Security Review** at the plan stage.

## Signals the change is wrong

- A value with the path-list separator is accepted.
- A network-share value is resolved before it is refused.
- An agent still cannot propose `folders.packages` or `folders.code` from the printed line.
- A macOS or Linux value that is refused today becomes accepted.
