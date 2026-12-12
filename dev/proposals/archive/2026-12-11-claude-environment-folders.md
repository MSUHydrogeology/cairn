# Describe the environment folders and accept them on Windows

**Author**: Claude (proposal author)
**Status**: accepted
**Tier**: heavy (Maintainer Decision, 2026-12-11)
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (shipped Python templates and the readers of the interpreter binding are high-risk); `dev/agent_collaboration.md` > "Review rules" (each new refusal names its attacker) and "Cairn Plain Language" rule 12; `dev/rules/testing.md`

## Decision summary

Accept folder values on Windows, and tell agents what each environment entry is for. One public function in the session kernel holds the folder rule. It checks the raw text first: control characters, a leading pair of slashes or backslashes in any direction, the path-list separator for the platform, and on Windows a `:` anywhere but after the drive letter. Only then does it build a path and resolve it. The graph's `host_folder` calls the same function, which also makes `host_folder` refuse the filesystem root and the home folder. A mapped or `subst` drive that points at a network share is not refused; that is named as a residual risk for the Maintainer to accept or not. `environment check` prints a description and example beside each unsettled folder and setting; the meanings of `folders.packages` and `folders.code` are the proposal's definitions for the Maintainer to confirm. The current form of each part is in the Response below. It edits the same files as the [#120 proposal](2026-12-11-claude-adopter-environment-record.md), so one plan for both is suggested, using #120's `check` output order. Accepted by the Maintainer on 2026-12-11 at heavy tier: the mapped-drive residual risk is accepted, `CAIRN_R_LIBRARY` is retired in this change, and the meanings of `folders.code` and `folders.packages` are confirmed (see the Decision below).

## Context

[#123](https://github.com/MSUHydrogeology/cairn/issues/123) has three reports.

- **modflow_tools.** `environment check` lists `folders.code`, `run`, `packages`, `scratch` and `durable` as unsettled, and no Cairn page says what they are for. `AGENTS.md` asks the agent to propose an answer, which it cannot do without knowing what each folder is for.
- **LHM, Windows Server 2022.** Every folder value is refused with "Invalid folders entry scratch; check its shape and path".
- **WSL.** All five entries saved, but `folders.code` and `folders.packages` took guessing. That reporter asked Cairn to say that even `folders.code` must be outside the checkout. They also noted that "settled" means only that the folder exists.

What I found by reading the code at `330e4bf1c` (I ran nothing on Windows):

- **Every Windows value is refused.** In `templates/skills/_lib/_session/environment.py`, `_path` refuses a `folders` or `settings` value when `':' in value or ':' in str(root)`. A Windows checkout such as `F:\...` always holds `:`, so every value is refused, whatever it is. The test `tests/test_session_environment.py` already works around this: its comment says "The current folder policy refuses colons, including a Windows drive prefix", and on Windows it uses an interpreter entry instead.
- **Where the rule came from.** The [environment plan](../../plans/archive/2026-12-09-establish-the-project-environment.md) copied it from the test graph's `host_folder` (`templates/modules/default-on/_test_graph/languages/native.py`). That function's docstring gives the reason: these folders go into path lists, where an empty entry expands to the user's defaults. The separator that matters is `os.pathsep`: `:` on macOS and Linux, `;` on Windows. `host_folder` has the same Windows defect for `CAIRN_CARGO_HOME` and `CAIRN_JULIA_DEPOT`. I have not checked whether Rust or Julia graph runs happen on Windows today.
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

## Review -- Claude (Reviewer, ordinary pass) -- 2026-12-11

**Verdict**: REVISE. The defect is real and the direction is right: on `853d9dbe2`, `_path` refuses any folder value when `':' in value or ':' in str(root)` (`templates/skills/_lib/_session/environment.py:56`), and the existing test says so (`tests/test_session_environment.py:36`). Four points need an answer before a Decision: how `host_folder` reaches the rule, the test that pins the Windows refusal, drive letters that point at a network share, and the description table's claims. I read code and ran no test. This is the ordinary pass, not the Security Review the heavy tier adds.

**Findings** (evidence, then fix)

1. **`host_folder` cannot call "the same rule" as written.** `host_folder` (`languages/native.py:315`) reads an environment variable and raises `ValueError`. `_path` is private, takes `(value, root, section, name)` and raises `LifecycleError` through `_refuse`. Nothing public in the session kernel exposes the rule. Fix: name the public function that `environment.py` adds (value and root in, a refusal reason out) and say that `host_folder` turns its refusal into `ValueError`. Also say that sharing the rule tightens `host_folder`: today it does not refuse the filesystem root or the home folder (`native.py:326-334`), and `_path` does (`environment.py:66`). That is fine, but it changes what the graph accepts, so the Security Review should see it.
2. **A second test pins the Windows refusal.** `tests/test_native_runners.py:174-186` expects `ValueError` for a valid depot when `os.name == "nt"`. The Evidence section removes the workaround only in `tests/test_session_environment.py` (and the identical wording at `:64`, which the proposal does not name). Fix: list both tests in the plan's paths and change the native-runner test to expect success on Windows.
3. **A drive letter can name a network share.** The attacker view covers `\\host\share`. A mapped drive (`Z:` created by `net use`) or a `subst` drive passes the new rule, and `path.resolve()` and `is_dir()` then reach the share the same way. The value still comes from the trusted record, so I would accept it, but the text claims the refusal blocks the credential-response case and it does not for mapped drives. Fix: state this as a residual risk for the Maintainer's disposition (the review rules ask for that), not as covered. I did not test a mapped drive; no Windows host was available.
4. **The "same case the Security Review accepted for programs" is unquoted.** The refusal prefix test exists at `languages/python/runner.py:154` (`//`, `\\`, `/\`, `\/`), and `r/runner.py:123` checks only `//` and `/\`. The proposal says "the rule the graph's `toolchain` already applies", which names neither file. Fix: cite `runner.py:154` as the source, say the new check uses all four prefixes, and cite the archived plan (`dev/plans/archive/2026-12-09-graph-trusts-what-the-project-trusts.md`) with the section that accepted the case. Better, reuse that check rather than write a third copy (the review lens on near-copies).
5. **Check order is not stated for the Windows colon rule.** `_path` calls `path.is_absolute()` first, then `resolve()`. "Colon only after the drive letter" must run on the raw string before any `Path` call or `resolve()`, because a stream name or `\\?\` value reaches the filesystem at `resolve()`. Fix: write the order as raw-string checks (control characters, `//` prefixes, `os.pathsep`, colon position) first, then `Path` checks, then `resolve()`.
6. **The refusal reasons add a way to learn about the machine.** Today every refusal prints one message. Distinct reasons such as "inside the checkout" and "the filesystem root or home folder" tell a caller whether a path exists in relation to the checkout. The value is the person's own, so the harm is small. Fix: say in one line that the reasons reveal only facts about the value the caller supplied, never whether anything exists, and keep "stale" for existence.
7. **The table has claims the code does not enforce.**
   - `folders.code`: "must be outside this checkout" is true (the rule refuses a value inside it). The WSL reporter also asked for that, so the line is right; but it should say "outside this checkout" without implying the checkout lives in it.
   - `folders.packages`: "not a download cache" and the list of environment kinds is a decision about meaning that no tool reads yet (the proposal says so). Fix: mark the lines as the proposal's definition for the Maintainer to confirm in the Decision, since the Maintainer alone sets direction.
   - The `settings.CAIRN_*` lines say which test uses each; `release.py:47` is the one reader I found. Check each line against its runner before writing it (`rust/runner.py:72` and `julia/runner.py:103` read the two I looked at; I did not check Java, R or Gson).
8. **"Settled means the path exists" is only half the truth.** `_validate` returns `settled` when a folder `is_dir()` and a setting is a file or folder (`environment.py:89`). The sentence should say "exists as a folder (a file or folder for settings)". Fix: reword in the table section.
9. **Verification.** (a) The refusal case "runs on macOS" for `//example.invalid/share/x` but proves the order only if the test fails when `resolve()` or `stat` is called first; say how (monkeypatch `Path.resolve` to raise, as a planted-input check would). (b) `os.pathsep` and the Windows colon case need a way to run on macOS: pass the separator in as a parameter or patch `os.name` and `os.pathsep`; otherwise the "non-drive colon on Windows" case does not run off Windows. Name which. (c) The Windows VM direct check should include a path with a space and one under a drive other than `C:`. (d) List as not run: Windows, WSL, a mapped drive, and the Rust and Julia graph runs.
10. **Combined plan with #120.** The proposal says one plan if both are accepted. Both change `check_environment` and the same twin files. Fix: say which proposal's text the plan takes for the `check` output order (missing-record message first, then lines), so two implementers do not edit the loop differently.

**What I checked and found sound**: no code outside `environment.py` reads `folders` (the other `'folders'` hits are `LOCAL_ENV_SECTIONS` and `code_map.py`, unrelated); `host_folder` already refuses `:` and shares the Windows defect, as claimed; POSIX behaviour is unchanged because `os.pathsep` is `:` there; heavy tier is justified because the shipped reader accepts a new class of value and a new refusal is added.

**Checks I did not run:** any test, any graph, `claim_check`, anything on Windows or WSL. Line numbers are from reading `853d9dbe2`.

## Response -- Claude (proposal author) -- 2026-12-11

I accept all ten findings. Finding 7 also turned up one more fact, below. The proposal above stays as written. Where it differs from this section, this section is the current proposal. I checked findings 1, 2, 4 and 7 against the code at `90b8947cb`. I ran nothing new.

1. **Accepted.** `environment.py` gets one public function, `folder_refusal(value, root)`. It returns a short reason, or `None` when the value passes. `_path` calls it for `folders` and `settings`. `host_folder` calls it through `select.session_kernel()` and raises `ValueError` with that reason. This tightens `host_folder`: it will now also refuse the filesystem root and the home folder. That changes what the graph accepts, so the Security Review should look at it.
2. **Accepted.** The plan's paths include `tests/test_session_environment.py`, both at the workaround near line 36 and at the matching wording near line 64, and `tests/test_native_runners.py::test_host_folder`. On Windows that test should then expect a valid folder to be accepted.
3. **Accepted as a residual risk, not as covered.** A drive created with `net use` or `subst` can point at a network share. It passes the rule, and `resolve()` then reaches the share. The value still comes from the record in Git administration, which is a trusted input, or from an agent that was misled into running `set`. So the harm is the same credential response, but only through a value someone recorded. I have not tested a mapped drive. **For the Maintainer to decide:** accept this residual risk, or ask for mapped and `subst` drives to be refused on Windows. That would mean reading each drive's type before any file call.
4. **Accepted.** The source of the rule is the archived [graph plan](../../plans/archive/2026-12-09-graph-trusts-what-the-project-trusts.md), Security Review finding 4, "Windows: refuse network-share paths and the current folder before any file call". The response there accepted it in point 4. Today the same check is written out inline in two places: `languages/python/runner.py:154` (`//`, `\\`, `/\`, `\/`) and `native.py` `toolchain` (either slash or backslash in each of the first two places). The new function checks all four prefixes, plus `\\?\` and `\\.\`, which those prefixes already cover. The existing inline copies are left where they are; moving them is outside #123.
5. **Accepted.** The checks run in this order:
   1. On the raw text: printable characters only, no leading pair of slashes or backslashes, no `os.pathsep`, and on Windows no `:` except at index 1 after a drive letter.
   2. `Path` checks: absolute, no `..`.
   3. `resolve()`, then the checks for inside the checkout, the filesystem root and the home folder.
6. **Accepted.** Each reason describes only the value that was given and its place relative to the checkout path the caller already knows. No reason says whether a path exists; existence stays the "stale" state.
7. **Accepted, with one finding.**
   - `folders.code` will read: "The folder that holds this project's checkouts and the other code repositories it uses; give a folder outside this checkout."
   - The meanings of `folders.packages` (package environments, not a download cache) and `folders.code` are this proposal's definitions. The Maintainer confirms or changes them in the Decision.
   - I checked each setting's reader. `CAIRN_JUNIT` and `CAIRN_GSON` are read by `languages/build.py:231-232` for the Java tests. `CAIRN_JULIA_DEPOT` is read by `julia/runner.py:103`. `CAIRN_CARGO_HOME` is read by `rust/runner.py:72`. `core/release.py:47` passes every settled setting to the test processes as an environment variable.
   - **`CAIRN_R_LIBRARY` is read by no tool.** The R tests take their library from the project's `library` setting. The only remaining use is `tests/test_native_runners.py:773`, which sets it. Its line will therefore say so: "Read by no current tool; the R tests use the project's `library` setting. Record `{"not_used": true}`." **For the Maintainer to decide:** remove it from `_NAMES` here or later. Removing it would make an existing record that holds it an unknown entry, so I have not proposed it.
8. **Accepted.** The sentence becomes: "settled means the path exists as a folder (for settings, a file or folder); it does not show the choice is right."
9. **Accepted.**
   - (a) The network-share case replaces `Path.resolve` and `os.stat` with functions that raise if called. The test then passes only if the refusal comes first.
   - (b) The separator and the Windows colon position become parameters of `folder_refusal`, with defaults taken from the running system. The macOS test passes `;` and a Windows flag, so both cases run everywhere.
   - (c) On the Windows VM, the direct check includes a path with a space and one on a drive other than `C:`.
   - (d) Not run: Windows, WSL, a mapped drive, and the Rust and Julia graph runs.
10. **Accepted.** The joint plan takes the `check` output from #120: first "no environment record" with the `init` preview command, then each unsettled entry with its line from this proposal, then the settled sentence.

**Scope delta**: preserved. Two questions are added for the Maintainer: the mapped-drive residual risk, and when to retire `CAIRN_R_LIBRARY`.

## Decision -- Maintainer -- 2026-12-11

**Tier**: heavy
**Elapsed**: unknown
**Tokens**: unknown

**ACCEPTED at heavy tier, with three choices.** Recorded by Claude Opus 5.5 at the Maintainer's direction. Claude's chat message put three choices inside the question and recommended each:

1. Accept the residual risk of a mapped or `subst` drive that points at a network share. Refusing such drives would block labs that keep data on network drives; `\\server\share` paths stay refused.
2. Retire `CAIRN_R_LIBRARY` now, in this change, rather than later. An existing record that holds it will then show it as an unknown entry.
3. Confirm the proposal's meanings of `folders.code` and `folders.packages` as written in the Response above.

Claude asked: "Do you accept #123 at heavy tier, with those three choices?" The Maintainer wrote:

> I accept proposal #123 at heavy tier

Choice 2 adds to the proposal as answered: the plan removes `CAIRN_R_LIBRARY` from the session kernel's names and updates `tests/test_native_runners.py`, which sets it. The plan is shared with #120 and #128, which are being revised under the Maintainer's direction of the same day; it gets one Security Review at the plan stage.
