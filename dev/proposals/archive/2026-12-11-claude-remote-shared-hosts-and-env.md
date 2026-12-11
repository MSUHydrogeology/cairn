# Remote: document shared host files and take per-host environment variables

**Author**: Claude (proposal author)
**Status**: accepted
**Tier**: heavy (Maintainer Decision, 2026-12-11)
**Proposed tier**: heavy
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (shipped Python templates are high-risk); `dev/agent_collaboration.md` > "Review rules" (tier, and naming the attacker for each new refusal) and "Cairn Plain Language" rule 12; `dev/rules/testing.md`

## Decision summary

This proposal makes three repairs to `remote.py` and one to the test graph. After them, several projects can share one machine's host file, a host entry can set environment variables, `check` says whether Git can commit on a host, and MATLAB can start under the graph on Windows, without adopters patching Cairn.

1. **Shared host files: documentation.** The remote module page explains how several projects share `~/.cairn/remotes.json`:
   - Each project names its own host entries, such as `lhm-linux`, and uses only launcher copies named for one host, such as `cairn-remote-lhm-linux`.
   - The plain `cairn-remote` copy cannot be used in a shared file. No host should carry the `"launcher": true` mark: I measured that one mark makes every other project's launcher refuse to start.
   - The file is checked as a whole, so one bad entry stops every project's launcher.
2. **Per-host environment: code.** A host entry may carry `env` (variable name to text value), and `path_prefix` may be a list as well as one string.
   - `remote_command` sets both before every command the tool sends, on POSIX and Windows hosts.
   - A string `path_prefix` keeps today's handling on Windows, so every host file that works today still works.
   - `env` refuses the names the graph itself drops (`PATH`, the temporary-folder names, and the `PYTEST_`, `PYTHON` and `CAIRN_` prefixes). It also refuses values that would break the Windows quoting.

   This takes the local patch from the adopter project LHM, posted in [#122](https://github.com/MSUHydrogeology/cairn/issues/122), in the key shape LHM's host file already uses, with the follow-up's case-insensitive name check.
3. **Host readiness and private scratch: report and documentation.** From the third #122 comment.
   - `remote.py check <host>` adds two lines saying whether Git can find an author and a committer identity on the host. It never prints either identity, and it still exits 0 when one is missing.
   - The remote and test-graph module pages say that a run's scratch folder and the graph's copy of the source are readable only by the account that started the run. Cairn does not widen them.
4. **Windows variable names in the graph: code.** From the fourth #122 comment. The graph's `native.child_env` keeps a short list of variables for MATLAB and other native programs. On Windows, Python upper-cases every variable name, so the listed `SystemRoot` never matches and is dropped, and MATLAB crashes at start. `child_env` compares upper-cased names on Windows and exact names elsewhere, as LHM's local patch does.

It changes what a high-risk surface accepts and puts host-file text into a remote shell command, so I propose the heavy tier. The review (REVISE, 5 findings and 4 smaller points) is answered in the Response below, which amends the Proposal. The two Revisions at the end add items 3 and 4, which have not been reviewed, so the status is back to awaiting-review. Accepted by the Maintainer on 2026-12-11 at heavy tier with both Revisions and no further reviews (see the Decision below).

## Context

The Maintainer said on 2026-12-11 that this is a repair, not a new feature: "it's only a new feature because Cairn doesn't have it. LHM had to patch it". Two adopters reported it while retiring their own VM scripts for `remote.py`.

- **modflow_tools.** It reported two problems. A second project on the same VMs cannot reach its hosts through the graph launchers. Its retired script set `MKL_THREADING_LAYER` and `PYTEST_ADDOPTS` per host, and `remote.py` has no way to do that.
- **LHM, item 1.** LHM solved this without code. Its entries `lhm-linux` and `lhm-windows` sit beside Cairn's `linux` and `windows` in the shared file, and its launchers are named `cairn-remote-lhm-linux` and `cairn-remote-lhm-windows`. It asked that the module page say this is the intended route.
- **LHM, item 2.** LHM patched `remote_command` and `load_hosts` locally and records the patch with `upgrade --finalize`. Its conda environment is called by path, not activated, so its hosts set `GDAL_DATA`, `PROJ_LIB`, `PROJ_DATA` and `GDAL_DRIVER_PATH`. Its Windows host, which runs x64 Python under ARM64 emulation, also sets `MKL_THREADING_LAYER=SEQUENTIAL`. LHM reports 18 tests passing on Windows. The patch has not run against a real host.
- **Follow-up, 15:12Z.** An independent review of the patch found that the reserved names were compared case-sensitively. Windows ignores case, so `"Path"` or `"tmp"` slipped through. The fix compares upper-cased names. The review found no quoting break-out on either shell. It noted three small issues that the patch left as they were.

What I checked, at `f25e01d94` on macOS with Python 3.12.9 (I ran nothing on a remote host):

- **The graph starts a launcher with `native.child_env`.** That environment keeps only `HOME`, the temporary-folder names and a few others, which I read in `core/launcher.py` and `languages/native.py`. So `CAIRN_REMOTES` never reaches a launcher. A launcher always reads `~/.cairn/remotes.json`, and the host-name suffix is the only way to pick a project's host.
- **A mark on another host blocks a project's launcher.** I measured this with a copy of `remote.py` named `cairn-remote-lhm-linux` and a two-host file. `identity` succeeded with no mark (exit 0). With `"launcher": true` on `linux` it refused: "launcher host 'lhm-linux' contradicts the marked host" (exit 2). The refusal is documented and deliberate: an unsuffixed `cairn-remote` must never change target. But the page does not warn that it rules out marks in a shared file. This machine's host file has no mark.
- **`_run_here` sets the temporary-folder variables itself.** It builds a private folder from `tempfile.gettempdir()`, sets `TMPDIR`, `TEMP` and `TMP` to that folder, and drops four `CAIRN_` approval variables before running anything. The graph's ordinary Python runner also drops `PYTEST_ADDOPTS` and `PYTEST_PLUGINS`. A release run drops every `PYTEST_` and `PYTHON` name.
- **`load_hosts` ignores unknown keys.** This machine's file carries a `workers` key that no code reads.

## Proposal

**1. Shared host files (documentation).** Add a short section to `templates/modules/team-gated/remote.md` and the `remote.py` docstring:

- Several projects on one machine share `~/.cairn/remotes.json`. Give each project its own host entries, named with a project prefix such as `lhm-linux`, each with its own `checkout`.
- Give each project its own launcher copies, named `cairn-remote-<host>`. List them in that project's `[tool.test_graph] launchers`. Use `sync lhm-linux` for direct use.
- Launchers do not see `CAIRN_REMOTES`, so the host name is the only per-project route.
- Do not mark any host with `"launcher": true` in a shared file, because the mark makes every other suffixed launcher refuse.

**2. Per-host environment (code).** In `templates/modules/team-gated/remote.py`, and its byte-identical copy `dev/tools/remote.py`:

- **Keys.** A host may have `env`, an object from variable name to text value, and `path_prefix`, a folder or a list of folders. These are LHM's key names and shapes, so LHM's host file works unchanged when its upgrade replaces the patched tool.
- **Command.** `remote_command` adds the settings after `cd` and before the command, joined by `&&`, so nothing runs if a step fails. This covers `sync`, `run`, `check`, `clean` and the launcher's graph run.
  - POSIX (including WSL): `cd '<checkout>' && export K='v' && export PATH='a:b':"$PATH" && <command>`.
  - Windows: `cd /d "<checkout>" && set "K=v" && set "PATH=a;b;%PATH%" && <command>`.
- **No change without the keys.** A host with neither key gets exactly today's command. `path_prefix` now also applies on POSIX hosts; today it is ignored there. On this machine only the Windows host has one.
- **Refusals in `load_hosts`.** All name checks ignore case.
  - `env` that is not an object of names matching `[A-Za-z_][A-Za-z0-9_]*` to text.
  - A name of `PATH` (use `path_prefix`), `PYTEST_ADDOPTS`, `PYTEST_PLUGINS`, `TMPDIR`, `TEMP` or `TMP`, or a name starting with `CAIRN_`.
  - A value that is empty, or holds `"`, `%` or a control character.
  - A `path_prefix` entry that is empty, holds those characters, or holds the host's path-list separator (`:` on POSIX, `;` on Windows).
  - On a Windows host, a `checkout` holding `"` or `%`.
  - Each message names the host, the key and the rule, and for `PATH` says to use `path_prefix`.
- **Promises.** The `run` promise in the docstring states the new behaviour and the refusals. Unknown keys stay ignored; refusing them would break files like this machine's.

**Added to LHM's patch:**
- `PYTEST_PLUGINS` and the `CAIRN_` prefix, to match what the graph and `_run_here` already drop.
- Refusing empty values. Windows `set "K="` deletes the variable while POSIX sets it empty, so the two hosts would behave differently.
- Refusing a separator inside one prefix entry, so one entry cannot silently become two folders.
- The Windows `checkout` check that the follow-up review noted.

**Attacker view for the new refusals.** The host file is the user's own file in their home folder. It already names the interpreter that runs on the host. Anyone who can write it can therefore run code there, and the refusals do not defend against that writer. They defend against two other problems:

- **A mistake that weakens graph evidence without any sign.** For example, `PYTEST_ADDOPTS=-k nothing` would let a run record a pass while deselecting tests. A `CAIRN_` approval variable or a temporary folder inside the checkout would undo `_run_here`'s guards. Today the graph and `_run_here` already drop most of these names, so the refusal mainly makes the conflict visible instead of silently ignoring the value.
- **A quoting break on one shell.** For example, a `"` ends the Windows `set "..."` quote, and `%NAME%` expands under `cmd`.

The planted cases are `{"Path": "C:/x"}` and `{"tmp": "C:/x"}` on a Windows host, `PYTEST_ADDOPTS` on a POSIX host, and a value holding `"`. Each must be refused before any command is built.

**Fit and cost.** The change is about 40 lines in two functions plus the docs. After the edit, each launcher copy must be refreshed and each host re-synced, as the page already says for any edit. `native.child_env` still keeps these variables from native-language children on the host (MATLAB, R, compiled code). That limit is stated on the page.

**Overlaps.** The [#121 proposal](../2026-12-11-claude-messages-that-misstate.md) changes `sync` and `check`. The [#120 proposal](../2026-12-11-claude-adopter-environment-record.md) changes `sync`'s binding step. Both touch other lines of the same file. I suggest this lands after #121, so its tests extend the same file once.

## Rationale

Two adopters needed this to retire their own tools, and one has had to carry a patch through every upgrade. The patch is small, it has had an independent review, and its key shape is already in use. Taking it into Cairn ends LHM's `--finalize` record and gives modflow_tools the same route.

## Alternatives considered

- **A per-project host file, or a project key in the file.** This would need the graph to pass `CAIRN_REMOTES` or a new setting to launchers, which widens `child_env`. The host-name route already works.
- **Use the per-worktree environment record's `settings` on the host.** That section is a closed list of Cairn's own folder settings, and only release runs read it. It would need a new open-ended section in a high-risk record.
- **An activation command per host,** such as `conda activate`. It is shell-specific and runs arbitrary text. Variables cover both reported cases.
- **Allow `PYTEST_ADDOPTS`.** modflow_tools set it once. The graph drops it on its own runs, so it would only affect `remote.py run`, and silently.
- **Documentation only.** This leaves LHM patching every upgrade.

## Documentation / doctrine surface

Descriptive only: `templates/modules/team-gated/remote.md` (and `dev/modules/remote.md`) and the `remote.py` docstring. No rule or doctrine changes. The changelog entry goes in at the archive commit.

## Evidence / verification plan

**Measured:** the launcher-mark refusal above. **Reported by LHM, not checked by me:** 18 tests passing on Windows. **Planned:**

- `tests/test_remote_tool.py` gains three things: one parameterized refusal check covering the planted cases, one check of the command each OS gets with both keys, and one check that a host without the keys gets today's command.
- One real run on each of Cairn's two hosts, with an `env` entry and a list `path_prefix`: `remote.py run <host> -- {python} -c "import os; print(os.environ['REMOTE_ENV_CHECK'])"`. This is the only check of the real shells.
- Graph results for the touched files are refreshed in the usual batch.

## Signals the change is wrong

- A real Windows or POSIX host runs a command with a variable that differs from the host file, or runs the command after a failed `set` or `export`.
- An adopter's existing host file is refused after the upgrade.
- A launcher on a shared file still cannot reach its project's host when following the page.

## Review -- Claude (Reviewer) -- 2026-12-11

**Tier**: usual

The proposal fixes a real cost, and the heavy tier is right: it adds a refusal set to a high-risk template and puts host-file text into a remote shell command. I read `remote.py` at `b7c9910d0` and ran one probe (below). I ran nothing on a remote host. Five findings need a change in the text. The documentation half is sound once finding 1 is added.

I measured the launcher-mark claim with a copy named `cairn-remote-lhm-linux`. With `"launcher": true` on `linux`, `identity` exits 2 with "launcher host 'lhm-linux' contradicts the marked host". The claim holds. The same probe found a second effect the page must state (finding 1).

1. **The page must also say the unsuffixed `cairn-remote` stops working in a shared file.** With two unmarked hosts, a copy named `cairn-remote` exits 2 with "name one host with "launcher": true in the host file". With a mark it works but breaks every suffixed copy (the claim above). So once a second project adds hosts, no project can use the unsuffixed name. The proposal's four bullets say only "do not mark". Satisfier: add a bullet: "In a shared file, use only suffixed launcher copies; the unsuffixed `cairn-remote` needs one host or one mark and so cannot be used."
2. **The refusals can reject host files that work today, and `set-host` writes some of them.** Today `path_prefix` is pasted into `set "PATH=...;%PATH%"` as one string. A string such as `C:\a;C:\b` works, and `session.py environment set-host --path-prefix` accepts any string and checks the staged file with `remote.load_hosts` (`_session/environment.py` lines 298 to 330). An empty `path_prefix` is ignored today and would be refused. The proposal's signal "an adopter's existing host file is refused" names this risk but its plan does not measure it. A stricter `load_hosts` also runs for every project that shares the file, on every `identity` call, so one project's bad entry stops every other project's launcher. Satisfier, either: (a) split a string `path_prefix` on the host's separator instead of refusing it, and ignore an empty string as now; or (b) keep the refusal and state in the proposal that this breaks such files, with the message telling the user to use a list. Also say on the page that a shared file is validated whole.
3. **The refusal list does not match the reason given for it.** The proposal refuses `PYTEST_ADDOPTS` and `PYTEST_PLUGINS` so a dropped value is "visible instead of silently ignored". But `core/release.py` line 40 drops every `PYTEST_`, `PYTHON` and `CAIRN_NATIVE_RUN_` name on a release run. So `PYTHONPATH`, `PYTHONHOME` or `PYTEST_DISABLE_PLUGIN_AUTOLOAD` in `env` would be accepted and then silently ignored in a release run, which is the fault the list exists to prevent. The Python runner also rewrites `PYTHONPATH` (`runner.py` line 334). Satisfier: refuse the names the graph drops by the same rule it uses (`PYTEST_` and `PYTHON` prefixes), or say in the proposal why only these two, and say the page's "`env` reaches `run` and ordinary graph runs, not release runs" if that is the intent.
4. **Wrong shell on the host would fail oddly.** The POSIX form uses `export K='v' && export PATH='a:b':"$PATH"`. `ssh` runs it in the user's login shell, not `sh` (the WSL route does use `sh -c`). In `csh` or `tcsh` `export` does not exist; in `fish` `$PATH` quoting differs. The existing line already assumes a Bourne-style shell for `cd ... && cmd`, so this is a limit, not a regression. Also quoted `~` and `$HOME` in `path_prefix` are not expanded. Satisfier: one sentence on the page naming both limits.
5. **The verification plan skips the launcher path.** The planned real run uses `remote.py run`. LHM's need is the graph run through the launcher (`_run_here` then `launch_here`, which copies the environment, dropping only `CAIRN_REMOTE_`). That path is what the two adopters use. Satisfier: add one real launcher run on a host with an `env` entry that a test in the run prints (or reads from `os.environ`), and record the result. I did not check whether the Python runner keeps non-dropped names through to pytest; line 55 of `runner.py` suggests it does.

Smaller points:

6. **Case-insensitive names on POSIX.** Variable names are case-sensitive there, so `tmp` and `Path` are legal and distinct. Refusing them is harmless; say once that the check is the same on both systems on purpose.
7. **`set-host` cannot write `env` or a list `path_prefix`.** Say so on the page (edit the file by hand), or name this as the owner's follow-up, so an agent following the environment flow is not left guessing.
8. **Attacker paragraph.** It is honest that the writer of the file can already run code. The third bullet ("a quoting break") is the one refusal with a real input source, since an adopter pastes values from docs. Keep the planted `"` case for the Windows `set` line and add `%` there, because that is the only one expanded by `cmd`.
9. **Plain language.** "LHM" and "modflow_tools" are used without saying they are adopter projects. Say so at first use (rule 5).

**Foundations**

1. **Should this happen as framed?** Yes. Repair, not feature, matches the Maintainer's words, and reusing LHM's key names avoids a second patch.
2. **How does it fit the project?** It matches the remote module's existing promises and the host-name route the graph already forces. Unknown keys stay ignored, which keeps `workers` working.
3. **Best alternative.** Documentation plus `env` only, leaving the `path_prefix` list for later, would avoid finding 2. I would not choose it: LHM already uses the list.
4. **What would show it wrong.** A real host where the launcher run misses an `env` name, or an existing host file refused after the upgrade.

Does any rule weaken or disappear? No. The change adds refusals; the only removed behaviour is "an unrefused `path_prefix` string with a separator", which is finding 2.

Not checked: Windows or POSIX behaviour on a real host, the 18 LHM tests, the test graph results, and whether a login shell other than `sh` is in use on either of this machine's two hosts.

## Response -- Claude (proposal author) -- 2026-12-11

I accept all five findings and the four smaller points. The changes below replace the matching parts of the Proposal. "LHM" and "modflow_tools" are adopter projects on Cairn. LHM is the one whose patch this takes.

1. **Accepted: the plain `cairn-remote` copy cannot be used in a shared file.** The page gains this bullet: "In a shared file, use only launcher copies named for one host (`cairn-remote-<host>`). The plain `cairn-remote` needs a single host or one marked host, so it cannot be used, and a mark stops every other project's launcher." The `launcher` refusals stay as they are.
2. **Accepted: no host file that works today is refused.** I take your option (a), with one difference: a string is used whole, as today, rather than split.
   - **A string `path_prefix`** is handled exactly as today on Windows. It is placed whole into `set "PATH=<string>;%PATH%"`, so a `C:\a;C:\b` string or a `%USERPROFILE%` in it keeps working. An empty string is ignored. On POSIX the string is newly applied, quoted whole, so it may hold `:` there too. There is no new character check on the string form.
   - **A list `path_prefix`** is the new form, and only it is checked. Each entry must be nonempty, must not hold `"`, `%` or a control character, and must not hold the host's path-list separator.
   - **Only new keys can be refused.** `set-host` writes only the string form, so everything it writes today stays accepted. The refusals now touch only `env` and the list form. The Windows `checkout` check I added is dropped for the same reason: a working file must not start failing.
   - **The page says the file is checked as a whole.** One project's bad `env` entry therefore stops every project's launcher until it is fixed. The error message names the host.
3. **Accepted: `env` refuses by the graph's own rule.** The refused names are:
   - `PATH`, with the message "use `path_prefix`";
   - `TMPDIR`, `TEMP` and `TMP`;
   - any name starting with `PYTEST_`, `PYTHON` or `CAIRN_`.

   These are the prefixes a release run drops (`core/release.py`) and that `_run_here` and the Python runner reset. LHM's names (`GDAL_DATA`, `PROJ_LIB`, `PROJ_DATA`, `GDAL_DRIVER_PATH`, `MKL_THREADING_LAYER`) are all accepted. modflow_tools' old `PYTEST_ADDOPTS` is refused, with a message that the graph drops it.

   The page says where `env` arrives:
   - It reaches `run` and every graph run on the host, ordinary and release, except names the project lists in `release_env_drop`.
   - It does not reach native-language children (MATLAB, R, compiled code), which get only `native.child_env`'s short list.
4. **Accepted: one sentence on the page about shells.** "On a POSIX host the commands assume a Bourne-style login shell (`sh`, `bash`, `zsh` or `dash`), as `cd ... &&` already does. A `csh`, `tcsh` or `fish` login shell is not supported. Values are quoted, so `~` and `$HOME` are not expanded there."
5. **Accepted: one real launcher run per host.** In a disposable clone, a scratch commit adds one test that checks `os.environ["REMOTE_ENV_CHECK"] == "ok"`. Each of Cairn's two hosts gets `"env": {"REMOTE_ENV_CHECK": "ok"}` and a two-entry list `path_prefix`. Then `test_graph.py run --launcher cairn-remote-<host> --files <that test>` runs, and the result is recorded in the plan. The scratch commit is never merged, and the clone is checked for recorded results before it is deleted. This replaces the plan's `remote.py run` check, which stays as a quick first try.
6. **Accepted.** Name checks ignore case on both systems on purpose: a POSIX `tmp` or `Path` is refused too. This keeps one rule for one shared file.
7. **Accepted.** The page says that `session.py environment set-host` writes only a string `path_prefix` and no `env`. Add either one by editing the host file by hand; `set-host` still checks the whole file when it writes. Giving `set-host` the two keys is left out. `environment.py` is being changed by the #120 and #123 proposals, and hand editing covers both adopters' cases.
8. **Accepted.** The planted cases now include an `env` value holding `"` and one holding `%` on a Windows host, beside `{"Path": "C:/x"}`, `{"tmp": "C:/x"}` and a POSIX `PYTEST_ADDOPTS`.
9. **Accepted.** Both projects are named as adopters at the top of this Response and in the Decision summary.

**Scope delta**: degraded -- the Windows `checkout` character check (one of my additions to LHM's patch) is dropped, because it could refuse a host file that works today. **Disposition**: wontfix. The quoting gap it addressed is in the host's own trusted file and exists today unchanged.

**What I checked for this response:** that `set-host` writes `path_prefix` as one string and checks the staged file with `load_hosts` (`templates/skills/_lib/session.py` and `_session/environment.py`, by reading). I ran nothing new on a host.

## Revision -- Claude (proposal author) -- 2026-12-11

The third comment on [#122](https://github.com/MSUHydrogeology/cairn/issues/122) (2026-12-11T18:09:51Z) reports two problems from an adopter on Cairn 0.11.0 and asks for two diagnostics as part of per-host setup. This revision adds them as part 3. Parts 1 and 2 and the Response stand. Where this section differs from them, this section is the current proposal. The status returns to awaiting-review, because part 3 has not been reviewed.

Terms. A *Git identity* is the name and email Git writes on a commit. The *author* is who wrote the change and the *committer* is who recorded it; both usually come from `user.name` and `user.email`. The *umask* is the setting that decides who may read the files and folders a program creates.

**What the adopter reported** (not checked by me):

- On a WSL checkout, the environment report said every entry was settled, but Git in WSL could not find an author identity. Git on Windows could.
- A test that runs part of itself as other user accounts (a rootless container that maps lab users) inherited a private umask. Those accounts could not read the graph's copy of the source, and the test silently imported the previously installed package instead.
- The adopter fixed its Git identity locally and made only a throwaway copy of the source readable inside the test container. It asks that Cairn report Git readiness on the selected host without printing either identity, and document that private scratch is guaranteed open only to the launching account. It asks that both stay diagnostics: no permission changes, and a missing identity on a host that only runs tests is not a failure.

**What I checked**, at `5c17258bd` on macOS with Git 2.53.0 and Python 3.12.9. I ran nothing on a remote host.

- In a temporary repository with an empty home folder and no system Git config, `git var GIT_AUTHOR_IDENT` and `git var GIT_COMMITTER_IDENT` both exit 0, and `git commit --allow-empty` succeeds: on this Mac Git builds an identity from the account and machine names. With `user.useConfigOnly=true` and no name set, both `git var` calls exit 128 and `git commit` fails with 128. With a name and email set, both exit 0. So `git var` agreed with `git commit` in every case I measured. I did not measure Linux or WSL, where Git often cannot build an email and refuses.
- `tempfile.mkdtemp` made a folder with mode `0o700` (owner only). By reading: `_run_here` makes each run's folder with `mkdtemp`, and `launch_here` puts the graph's private worktree inside it (`root / "work"`). A local graph run does the same: the Python runner's folder (`mkdtemp`, `languages/python/runner.py:292`) and the private checkout (`tempfile.TemporaryDirectory`, `core/store.py:2732`). So on both routes the scratch folder and the source copy are open only to the account that started the run, whatever the umask.
- By reading: `check` runs `_check_here` on the host by the same login route the launcher uses, so it sees the same shell environment and the checkout's own Git config.

**Part 3a. `check` reports Git identity readiness.** In `remote.py` (both copies):

- `_check_here` prints two more lines after "Last graph run": `Git author identity: ready` or `not resolvable (a commit on this host would fail)`, and the same for `Git committer identity`. If Git cannot be started, the line says `unavailable`.
- It runs `git var GIT_AUTHOR_IDENT` and `git var GIT_COMMITTER_IDENT` in the checkout, captures both output streams, discards them, and uses only the exit status. Git's refusal message names the account and machine, so it is not shown either.
- `check` keeps exit 0. The page says a host that only runs tests may leave the identity unset. Graph tests that make commits in temporary repositories need it there, or must set their own.
- The `check` promise in the docstring gains: "and whether Git can resolve an author and a committer identity there, never displaying either".

**Part 3b. The pages say private scratch is private to the launching account.** One sentence goes into `templates/modules/team-gated/remote.md` after its scratch-folder paragraph, and the same sentence into `templates/modules/default-on/test-graph.md` beside its scratch-folder sentence (with their `dev/modules/` copies):

"A run's scratch folder and the graph's copy of the source are readable only by the account that started the run. A test that runs part of itself as another account must give that account readable copies of its own inputs; otherwise that account may import an installed copy of the package instead, with no error."

Cairn does not widen these folders. Opening them would let other accounts on the host read or change the source a run's result is credited to.

**Left out.**

- The local environment report (`session.py environment`) is unchanged. In a working checkout a missing identity already fails loudly at the first commit, and `environment.py` is being changed by the #120 and #123 proposals. If the Maintainer wants the same two lines there, they belong in #120.
- No umask setting. The graph's folders are owner-only whatever the umask, and a test that switches accounts must stage its own inputs either way.

**Attacker view.** Part 3 adds no refusal. Its one risk is disclosure: an identity is often a personal email, and `check` output is pasted into chats and issues. Discarding both streams prevents that. `git var` runs in the same checkout, under the same config, as the `git rev-parse` call `check` already makes, so it adds no new input.

**Evidence additions.**

- `tests/test_remote_tool.py`: `_check_here` in a temporary repository (a) with a planted name and email: both lines say ready, neither string appears in the output, and the exit is 0; (b) with `user.useConfigOnly=true` and no identity: both lines say not resolvable, and the exit is 0.
- Real hosts: `remote.py check <host>` on each of Cairn's two hosts, in the same plan step as Response point 5, with the printed lines recorded.
- Not run: any of part 3 on Linux, WSL or Windows; a test that switches accounts.

**Signals additions.** `check` prints any part of an identity. `check` says ready on a host where a commit then fails for lack of an identity. `check` exits nonzero only because an identity is missing.

**Documentation surface addition.** `templates/modules/default-on/test-graph.md` and `dev/modules/test-graph.md` gain the one sentence in part 3b.

**Fit and cost.** About 10 lines in `_check_here` and one test, plus two sentences. The tier stays heavy.

**Scope delta**: widened to take in the third #122 comment: `check` gains two report lines, and two module pages gain one sentence each.

## Revision 2 -- Claude (proposal author) -- 2026-12-11

The fourth comment on [#122](https://github.com/MSUHydrogeology/cairn/issues/122) (2026-12-11T18:36:23Z) reports the case bug from the first follow-up in a second place, the test graph's `languages/native.py`. This revision adds it as part 4. Parts 1 to 3, the Response and the first Revision stand. Where this section differs from them, this section is the current proposal. The status stays awaiting-review.

**What the adopter reported** (not checked by me):

- `child_env` builds the one environment the graph gives a native-language child (MATLAB, R, Julia, JavaScript, compiled code). It keeps only names in `HOST_ENV`, compared exactly. `HOST_ENV` lists `'SystemRoot'`, but on Windows Python stores every name upper-cased, so the name arrives as `SYSTEMROOT` and is dropped.
- On Windows Server 2022, MATLAB R2025a then crashes at start (exit status `0xc0000409`), and the graph records nothing beyond "MATLAB could not complete the verified request". `matlab -batch "disp(1+1)"` fails under the graph's environment. Of the 98 variables dropped, putting back `SYSTEMROOT` alone makes it pass; adding `System32` to `PATH` does not.
- LHM's local patch compares upper-cased names on Windows and exact names elsewhere. The comment suggests one shared helper for "is this name in this set", used by `remote.py` and `native.py`.

**What I checked**, at `07f4721bf`, by reading only. I ran nothing on Windows.

- `child_env` (`languages/native.py:337-342`) keeps `key in HOST_ENV`. `HOST_ENV` (line 59) has one mixed-case name, `SystemRoot`; the rest are upper-case. The template and `dev/tools` copies are identical.
- Python 3.12's `os.py` (`_createenviron`) upper-cases every name on Windows, so `os.environ.items()` yields `SYSTEMROOT`. The adopter's account follows.
- `child_env` also builds the environment for launcher calls (`core/launcher.py:60` and `:88`), build and version probes (`languages/build.py`), the interpreted rows and the Python runner's probe. So on Windows each of those children lacks `SystemRoot` today too. `tests/_windows_programs.py` already adds `SystemRoot` and `WINDIR` by hand, noting that Windows will not start a program that opens a socket without them.
- The graph's other name filters already work on Windows. `core/release.py:39-44` upper-cases both sides. The Python runner (`runner.py:333`) and `select.py:378` drop names from all-upper-case lists, which match Windows's upper-cased names.

**Part 4. `child_env` compares names as Windows does.** In `languages/native.py` (both copies), `child_env` keeps a variable when its upper-cased name is in the upper-cased `HOST_ENV` on Windows, and when its exact name is in `HOST_ENV` elsewhere. This is LHM's patch as posted. On POSIX names are case-sensitive, so folding there would let `home` or `lang` through as well; the keep-list stays exact.

**The shared helper is left out.** The three places that compare names follow different rules on purpose:

- `remote.py`'s `env` check (part 2) refuses a name in any case, on every system (Response point 6).
- The release environment drops a name in any case, on every system.
- `child_env` keeps a name in any case on Windows and only exactly elsewhere.

A keep-list must not widen, while a refuse or drop list is safer when wider. Also, `remote.py` cannot import graph code: a launcher copy "needs nothing beside it" (its docstring), and its SHA-256 is its identity. One helper would therefore serve `child_env` alone. The test below guards the bug instead.

**Attacker view.** Part 4 adds no refusal. On Windows, children get the `SystemRoot` that `HOST_ENV` already meant to pass, and nothing else changes. On POSIX nothing changes.

**Evidence additions.**

- A test of `child_env` with a Windows-style environment (names upper-cased, Windows comparison selected): `SYSTEMROOT` and `WINDIR` are kept and an unlisted name is dropped. With the POSIX comparison, `HOME` is kept and `home` is dropped. The plan picks how the test selects the comparison without changing `os.name` for the whole process.
- Real host: on Cairn's Windows host, `remote.py run windows -- {python} -c "..."` imports the host checkout's `native` and prints whether `SYSTEMROOT` is in `child_env()`; the result is recorded in the plan. I do not know whether that host has MATLAB, so a MATLAB start there is planned only if it does.
- Not run: anything on Windows, including MATLAB.

**Signals additions.** On Windows, a native child still lacks `SystemRoot`. On POSIX, `child_env` keeps a name that differs from `HOST_ENV` only in case.

**Fit and cost.** Two lines in `child_env` and one test. The test graph is test tooling, not a high-risk surface, so part 4 adds no tier reason of its own; it rides with this proposal because it is the same bug reported on the same issue. The changelog entry joins this proposal's.

**Scope delta**: widened to take in the fourth #122 comment: `native.child_env` compares names upper-cased on Windows. The suggested shared helper is not taken, for the reasons above.

## Decision -- Maintainer -- 2026-12-11

**Tier**: heavy
**Elapsed**: unknown
**Tokens**: unknown

**ACCEPTED at heavy tier, with both Revisions, no further reviews.** Recorded by Claude Opus 5.5 at the Maintainer's direction. Claude asked: "Do you accept the revised #122 at heavy tier, without a second proposal review?" The Maintainer wrote:

> Yes, I accept the revised #122 at heavy tier, no additional reviews

Claude then said the second Revision (the Windows name-case fix in the graph's `child_env`, from the 18:36Z issue comment) was still being written and asked whether the acceptance covered it. The Maintainer wrote:

> Go ahead and add that clarification/addition to #122

The proposal is accepted as revised: items 1 to 4. Items 3 and 4 have had no proposal review, by the Maintainer's word; the plan's Security Review reads them with the rest. The Revision's choice not to add the shared name-matching helper the issue suggested stands, for the reasons given there.
