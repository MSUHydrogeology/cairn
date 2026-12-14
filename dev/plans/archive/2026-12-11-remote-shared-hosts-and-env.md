# Plan: Remote shared host files, per-host environment, Git readiness, and Windows names in the graph (#122)

**Source proposal**: [dev/proposals/archive/2026-12-11-claude-remote-shared-hosts-and-env.md](../../proposals/archive/2026-12-11-claude-remote-shared-hosts-and-env.md) (#122), accepted at heavy tier with both Revisions and no further proposal review (Maintainer, 2026-12-11)
**Status**: archived
**Plan review**: required(Internal + Internal Security Review)
**Opened**: 2026-12-11
**Rules that apply**: `dev/rules/protected-surfaces.md` (shipped Python templates are high-risk); `dev/agent_collaboration.md` > "Review rules", "Verification" and "Cairn Plain Language" rule 12; `dev/rules/testing.md`

## Build summary

Let a host entry in `remote.py`'s host file set environment variables and a list of `PATH` folders, document how several projects share one host file, make `check` say whether Git can commit on the host, and make the graph's `child_env` keep `SystemRoot` on Windows.

Proposed paths:
- `tests/test_remote_env_check.py` (made only in a disposable clone in Step 3; never committed here)

Two commits, then direct checks on Cairn's hosts `linux` and `windows`.

## What exists

Read at `afdae7d7a`. Each template below is byte-identical to its install.

- `templates/modules/team-gated/remote.py` (install `dev/tools/remote.py`).
  - `load_hosts` checks the whole host file (`~/.cairn/remotes.json`), so one bad entry stops every command. It ignores unknown keys.
  - `remote_command` builds every command the tool sends. Today it applies `path_prefix` only on Windows, whole, in `set "PATH=<prefix>;%PATH%"`.
  - `_git` passes the inherited environment, so a `GIT_WORK_TREE` overrides `-C` in `_unchanged` (Security Review probe).
- `templates/modules/default-on/_test_graph/languages/native.py`. `child_env` keeps `key in HOST_ENV`, so Windows's upper-cased `SYSTEMROOT` is dropped. Tests monkeypatch `HOST_ENV`.
- `session.py environment set-host` writes `path_prefix` only as a string and validates with `load_hosts`.

### Planned symbols

No new public symbol.

| Symbol | Job |
|---|---|
| `templates/modules/team-gated/remote.py::_check_settings` | New: refuse one host's unsafe `env` or `path_prefix`. |
| `templates/modules/team-gated/remote.py::_git_identity` | New: run `git var`, discard output, return a readiness word. |
| `templates/modules/team-gated/remote.py::load_hosts` | Modify: call `_check_settings` after the `os` check. |
| `templates/modules/team-gated/remote.py::remote_command` | Modify: add `env` and `PATH` steps. |
| `templates/modules/team-gated/remote.py::_check_here` | Modify: print two identity lines. |
| `templates/modules/team-gated/remote.py::_git` | Modify: drop inherited `GIT_` names. |
| `templates/modules/default-on/_test_graph/languages/native.py::child_env` | Modify: Windows name comparison; add `Promises:`. |

`code_map.py --planned` found no existing helper for these jobs. `remote.py` cannot import graph code, because a launcher copy stands alone. Revision 2 dropped the shared name helper.

## The work

Edit each template, then copy it to its install. Before each commit, run `intent.py list` and serialize. #120 and #121 also edit `remote.py`, and another session had edits open in the test-graph pages.

### Commit 1: remote module (parts 1 to 3)

- **`_check_settings`.** Name checks are upper-cased on every system.
  - `env` must map names to text, and each name must pass `re.fullmatch("[A-Za-z_][A-Za-z0-9_]*")`. Names reach the shell unquoted.
  - It refuses `PATH` (the message points to `path_prefix`), `TMPDIR`, `TEMP` and `TMP`, and the prefixes `PYTEST_`, `PYTHON` and `CAIRN_`.
  - Values must be nonempty and hold no `"`, `%` or control character.
  - A string, absent or `null` `path_prefix` is not checked. List entries follow the value rule and may not hold the host's separator; an empty list adds nothing. Any other type is refused.
  - Messages follow rule 12.
- **`remote_command`.** After `cd`, add the `env` steps in file order, then `PATH`, joined by `&&`. POSIX and WSL use `export NAME=<quoted>` and `export PATH=<quoted>:"$PATH"`. Windows uses `set "NAME=value"` and `set "PATH=<prefix>;%PATH%"`. A string is used whole; a list is joined with the separator. A host without the keys gets today's string, byte for byte.
- **`_check_here`.** Add the lines "Git author identity" and "Git committer identity", each `ready`, `not resolvable (a commit on this host would fail)` or `unavailable`. They come from `git var` with its output discarded. Exit stays 0.
- **`_git`.** Drop names whose upper-cased form starts `GIT_`. The command under test keeps the full environment.
- **Docstring.** Add the shared-file guidance and an `env` example. Update the `run`, `run COMMIT` and `check` promises.
- **`remote.md`, both copies.**
  - Add the Revision's scratch sentence.
  - **Shared files:** prefixed host entries and `cairn-remote-<host>` copies, no plain `cairn-remote`, no `launcher` mark. The file is checked whole.
  - **Per-host environment:**
    - the string and list forms (POSIX now applies `path_prefix`);
    - `env` reaches `run` and graph runs (release runs except `release_env_drop`), and native children only for `HOST_ENV` names such as `MLM_LICENSE_FILE`;
    - the refusals, noting that the character rule is needed only on Windows but applies everywhere;
    - `GIT_` names reach `sync`, `clean`, `check` and tests, not a launcher run's own Git;
    - a Bourne-style login shell, or `sh` on WSL, with no `~` expansion;
    - `set-host` writes neither new form, so edit the file by hand.
  - **Host readiness:** the identity lines; a test-only host may leave the identity unset.
- **`test-graph.md`, both copies.** Add the same scratch sentence.
- **Lock.** Scoped `install/scaffold.py upgrade --target . --finalize` for the three installs.

### Commit 2: `child_env` (part 4)

On Windows, compare upper-cased names against `HOST_ENV`, read at call time. Elsewhere keep exact matching. Add `Promises:`, the test and the lock row.

### Step 3: direct checks on the hosts

1. Copy the host file to the scratch folder, recording its SHA-256. In the copy, give each host `"env": {"REMOTE_ENV_CHECK": "ok"}` and a two-entry list `path_prefix`.
2. Refresh both launcher copies (`CAIRN_LAUNCHER_CAIRN_REMOTE_*`); if unset, ask the Maintainer where they live.
3. With `CAIRN_REMOTES` naming the copy, run `sync`, then `run` printing the variable and the first `PATH` entries, then `check` on each host.
4. On Windows, confirm `SYSTEMROOT` is in `child_env()`. Start MATLAB once if `where matlab` finds it.
5. Launchers read only the live file. Put the copy there, and from a disposable clone with a scratch commit of `tests/test_remote_env_check.py`, run `test_graph.py run --launcher cairn-remote-<host>` on that file. Then restore the file and confirm its SHA-256.
6. Check the clone for results and stray commits before deleting it. Record all results in the closeout.

### Not changed

- `set-host` options.
- The Windows `checkout` check (wontfix in the proposal).
- `launch_here` and `_run_here`, other than through `_git`.
- Other graph name filters.

There is no doctrine surface. The changelog and board are updated at archive.

## Scope check

The scope is the accepted proposal, plus one refusal on an existing key: a `path_prefix` that is not text, a list or `null`. Claude asked: "Do you allow the #122 plan to refuse a `path_prefix` value that is not text, a list or empty?" The Maintainer answered, 2026-12-11:

> yes

LHM's patch already refused `"` and `%` in values. I have not seen LHM's file, so it may still hold an empty value.

## Shown working

- **`tests/test_remote_tool.py`.**
  - One parameterized refusal test through `main(["run", ...])`. It expects exit 2, host and key on stderr, and no `_ssh` call. The cases:
    - Windows `{"Path": ...}`, `{"tmp": ...}`, and values holding `"` or `%`;
    - POSIX `PYTEST_ADDOPTS`;
    - a list entry holding `;`;
    - the names `"A\nB"` and `"1A"`;
    - `"path_prefix": 7`.
  - One test comparing full commands for a POSIX list, a POSIX string and a Windows list. The existing command tests cover hosts without the new keys.
  - One `_check_here` test on a real temporary repository with isolated config, reading output with `capfd`:
    - with a planted identity, both lines say `ready` and the identity is not printed;
    - with `user.useConfigOnly` and no identity, both say `not resolvable`.
    - Exit is 0 in both.
  - The existing safe-fields test gains the two lines.
- **`tests/test_native_runners.py`.** Swap `os` inside `native` only. On Windows `SYSTEMROOT` is kept; on POSIX `home` is dropped and `HOME` kept.
- **Once, not kept:** the Security Review probe through `_unchanged` with `GIT_WORK_TREE` set must return `False`.
- **Runs.**
  - `cmp` the twins, then run `verify_integrity.py`.
  - Run `test_graph.py run -n 2 --files` on what `select` picks, asking the Maintainer to approve more than 10 files.
  - Not run: a test that switches accounts, and MATLAB if it is absent.

### For the Security Review

The host file's writer can already run code, so the refusals guard against mistakes that weaken graph evidence and against breaks in `cmd` quoting. Part 3's only risk is disclosure, which `capfd` covers. Part 4 passes only `SystemRoot`. Both reviews' answers: no `GIT_` refusal, because `_git` covers it; `!` and case-only duplicates are wontfix.

## Plan review -- Claude (Reviewer, subagent) -- 2026-12-11

Role: Reviewer. Verdict: ACCEPT, with six non-blocking items I would fold in before coding. I read the plan and the live files at `8e7013c1d`. I ran `git var` by hand in a scratch repository; I ran no tests, installs, host commands or prose gates.

**What I measured.**
- `cmp` is silent for `remote.py`, `remote.md`, `test-graph.md` and `native.py` against their installs, so the twin claims hold.
- `remote_command` is as the plan says (line 138; POSIX form `cd '<checkout>' && ...`, Windows `set "PATH=<prefix>;%PATH%"` only when `path_prefix` is truthy). Every host command goes through it (lines 212 to 240, 314, 604, 670). `load_hosts` ends on the `os` check, so the new call fits after it.
- `child_env` is `key in HOST_ENV`, with `SystemRoot` the only mixed-case name, so the Windows drop is real. The two tests that monkeypatch `HOST_ENV` (`test_interpreted_rows.py` line 305) work with a call-time read.
- The graph's Python runner passes `os.environ` minus `PYTEST_ADDOPTS`, `PYTEST_PLUGINS` and three `CAIRN_` names to the tests (`runner.py` lines 55 and 331), so `env` does reach ordinary runs. The release run drops `PYTEST_`, `PYTHON`, `CAIRN_NATIVE_RUN_` and `release_env_drop` (`release.py` lines 37 to 44). Both match the page text.
- A launcher's children get only `child_env` (`launcher.py` lines 15, 60, 88), and `identity` calls `load_hosts`, so one bad entry does stop every launcher, as the plan says.
- `git var GIT_AUTHOR_IDENT`, run by me with an empty `HOME`: exit 0 on this Mac (Git guessed a name and address), and `GIT_COMMITTER_IDENT` with `user.useConfigOnly=true` exited 128 with its text on stderr. So the planted case (b) works. `git var` is strict in the same way `git commit` is, so `ready` is a fair word.

**Foundations**

1. **What already exists?** Nothing in the tree already does these jobs. The plan's own `code_map.py --planned` leads agree, and I found no helper that reads `git var` or checks name patterns for a host file. Keeping the `env` steps inline in `remote_command` is right, and `remote.py` cannot import the graph's filters (a launcher copy stands alone and is identified by its hash).
2. **Is the arc complete?** Yes, with the gaps below. Callers, twins, both pages, the lock rows, `set-host` (checked with `load_hosts`, no change needed) and the existing command tests are all named. `path_prefix` has no other reader in the repo (grep).
3. **Is there a simpler set of changes, including fewer tests?** No. The tests are grouped by promise class, and each would fail if its promise broke.

**Findings** (every one non-blocking; each names what closes it)

1. **Say `fullmatch` for the name rule, and test a name with a trailing newline.** The plan says a name "matching" `[A-Za-z_][A-Za-z0-9_]*`. A pattern ending in `$` with `re.match` accepts `"A\n"`, and `export A\n=v` is two shell lines. This file already uses `re.fullmatch` for similar checks, so the risk is small, but it is the one place a mistaken call would turn a refusal into a way past it. Satisfier: write "`re.fullmatch`" in step 1, and add `{"A\nB": "x"}` (and a name that starts with a digit) to the refusal test's cases.
2. **The one refusal on an existing key (Scope check 1): confirm it, and test it.** My recommendation is to keep it. A number, `true` or an object cannot name a folder, `set-host` writes only text, and ignoring it would hide the mistake on both systems. It does go against the Response's "only new keys can be refused", so it needs the Maintainer's word. Satisfier: the Maintainer confirms; add one case (`"path_prefix": 7` on a POSIX host) to the refusal test, so the refusal is guarded and not only described.
3. **Narrow what Step 3 changes in the live host file.** Step 3 rewrites `~/.cairn/remotes.json`, which is the file every other session's launcher reads and which this plan's own text calls shared. A slip there stops other work on this Mac until the SHA-256 is restored. Only the launcher run (item 7) needs the live file; items 4, 5, 6 and 8 are direct `remote.py` commands, and those honour `CAIRN_REMOTES`. Satisfier: do items 4 to 6 and 8 with `CAIRN_REMOTES` pointing at the scratch copy, and edit the live file only for item 7, restoring it straight after.
4. **`%` and `"` are refused on POSIX hosts with no threat there.** The accepted proposal states the rule without a system (line 67 of the archived proposal), and the plan follows it. On POSIX, `shlex.quote` makes both characters safe, so the refusal protects nothing there and rejects a value such as a URL-encoded path. The "For the Security Review" paragraph names only the Windows quoting break. Keeping one rule for one shared file is a fair reason, as Response 6 says for names. Satisfier: add one clause to the module page bullet and the security paragraph: "the `"` and `%` rule applies on every host so one file reads the same everywhere; it is needed only on Windows". No code change asked.
5. **Add one sentence on `GIT_` names, answering question 1.** See the answers below. Satisfier: in the page's `env` section add "`GIT_` names reach every Git command the tool runs on the host (`sync`, a launcher's fetch and worktree, the clean-checkout check); set only `GIT_AUTHOR_*` and `GIT_COMMITTER_*` there on purpose."
6. **The page's login-shell sentence should name the WSL route.** A WSL host runs `sh -c`, not a login shell. One clause closes it: "(a WSL host runs `sh`)". The sentence is otherwise accurate.

**Answers to the plan's three questions.**
1. **`GIT_` names: do not refuse.** `env` is the natural place to give a test-only host `GIT_AUTHOR_NAME` and `GIT_COMMITTER_EMAIL`, which the new `check` lines then report as `ready`; a prefix refusal would remove that. A stray `GIT_DIR` would be a mistake by the file's owner, who can already run code on the host, and it would mostly fail loudly in `sync`. Cost if wrong: a silent change in the clean-checkout check. Finding 5 is the cheap guard. This needs no Maintainer Decision, since it adds nothing.
2. **`!` on Windows: leave it, wontfix.** Delayed expansion is off by default, and the plan's other `cmd` forms already assume the default.
3. **Names differing only in case: leave it, wontfix.** The result is deterministic on each system and the reader sees both names in the file.

**Security read.** Each new refusal and its attacker. (a) `PATH`, `TMP*`, `PYTEST_`, `PYTHON`, `CAIRN_` names: no attacker, since the file's writer already chooses the interpreter; the harm is a mistake that silently weakens graph evidence (`PYTEST_ADDOPTS=-k nothing`) or moves scratch inside the checkout. The planted cases cover it. (b) `"`, `%` and control characters on Windows: input is a value pasted from docs; harm is a broken `set` quote or an expanded `%NAME%`; the planted `"` and `%` cases tell it apart. (c) Empty values: Windows `set "K="` deletes a variable and POSIX sets it empty; accepted in the Response. (d) Part 3 discloses nothing: both streams of `git var` are captured and dropped, and the `capfd` test reads file descriptors too. Part 4 refuses nothing. I see no path from the host file to a place with weaker trust than today.

**Scope-reduction check.** Every outcome the proposal's Response and Revisions accepted has a plan item (shared-file page, `env`, list `path_prefix`, `check` readiness, the account-switching sentence, the `child_env` fix, the real-host evidence). No Scope delta is needed.

**Checks not run.** No test, prose gate, install or host command. The Windows `set` forms, the `export` forms under each host's login shell, and `git var` on Cairn's two hosts are unverified until Step 3. I did not read LHM's host file (the plan says it has not either), so I cannot say its values pass the empty-value refusal.

**Questions for the Maintainer.** One: confirm finding 2, the refusal of a `path_prefix` that is not text, a list or `null`.

## Security Review -- Claude (Security Reviewer, subagent) -- 2026-12-11

Role: Security Reviewer. Verdict: ACCEPT, with two non-blocking findings. I read the plan, the plan review and the code at `2c1c33e05`: `remote.py`, `HOST_ENV` and `child_env` in `native.py`, the fixed Git environment in `git_read.py` and the remote page. I ran one probe of today's `_unchanged` in a scratch folder and then deleted it, plus two one-line shell checks. I ran no test, install or host command, and no prose gate except `claim_check.py` on this file.

**Threat model.** I agree with the plan. The host file belongs to its owner and already names the interpreter each host runs, so anyone who can write it can already run code there. Sharing the file adds no new writer, because each project's agents could already edit it. The new refusals guard against mistakes and quoting breaks, not against an attacker. I found no route from the host file into a place with weaker trust than today.

**What I checked and found sound.**
- `remote_command` has no caller outside `remote.py`. Outside it, only `_session/environment.py` imports `remote.py`, and only to call `load_hosts` (git grep). Every host therefore passes `load_hosts` before any command is built, so leaving the `env` name unquoted is safe once `_check_settings` has run. This makes the plan review's finding 1 (`re.fullmatch`) load-bearing. With `re.match`, a name such as `A;B` would pass on its first letter and reach the shell unquoted. I agree with that finding.
- Windows `set "NAME=value"`: inside the quotes, `cmd` takes `&`, `|`, `<`, `>`, `^` and parentheses literally. Only `"` and `%` can break out or expand (`!` too, under delayed expansion). The plan refuses both. The name rule also rejects bash function exports such as `BASH_FUNC_x%%` (bash itself rejects that name; I checked).
- POSIX `export NAME=<shlex.quote(value)>`: single quotes carry any value, so nothing can break out. If the name is one the shell treats as read-only (bash's `SHELLOPTS` or `UID`), `export` fails and the `&&` chain stops, so the command fails safe.
- The `PYTHON` refusal also protects the remote half itself. `remote.py _run_here` starts after the `env` steps, so without the refusal a `PYTHONPATH` could shadow the modules that check the bundle's SHA-256.
- Part 3: `git var` reads only config and identity for these two names. It runs no hook, editor or pager, so a checkout's own config cannot make it run code. Both output streams are captured. `TimeoutExpired` is a `SubprocessError`, so a Git that hangs reports `unavailable`. The `capfd` test would catch a leak through a child's file descriptors.
- Part 4 adds exactly one name to what native children get on Windows: `SYSTEMROOT`, the only mixed-case name in `HOST_ENV`, which that list was already meant to pass. Its value is a system folder, not a secret. POSIX behavior does not change.

**Findings** (both non-blocking; each names what closes it)

1. **A `GIT_` location name voids the launcher's "no change before and after" check.** `remote.py` promises that a launcher run happens in a private worktree "with no change before and after; otherwise the remote half exits 3 and the run gives no pass". `_unchanged` checks this with `git -C <worktree> status`. Git applies `GIT_WORK_TREE`, `GIT_DIR` and `GIT_INDEX_FILE` from the environment ahead of `-C`. My probe used a repository, a detached worktree at its commit and one changed file in that worktree. Today's `_unchanged` returned `False` with no `GIT_` names set. With `GIT_WORK_TREE` pointing at the main checkout at the same commit, it returned `True`. `git worktree add` also succeeded with that setting, so a whole launch would run. A host checkout at the synced commit is the normal state.
   The gap is not new. A shell profile can already set the variable, and the remote page already says profile variables reach every run. The plan makes it a one-line setting in a shared file, and it refuses `PYTEST_`, `PYTHON` and `CAIRN_` for the same harm ("would change what a run checks"). The plan review's answer still holds: no `GIT_` refusal, so `GIT_AUTHOR_*` and `GIT_COMMITTER_*` stay usable. The fix below refuses nothing.
   Satisfier: in `remote.py`, make `_git` pass `env={key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}`. This follows `git_read.py`, which already runs the graph's own Git reads with a fixed environment. The test command still gets the full environment. Move `_git` out of "Not changed". At implementation, show the planted case once: rerun the probe above through `_unchanged`, expect `False`, and record the command and result. No permanent test is needed. The plan review's doc sentence (its finding 5) then covers the rest: `GIT_` names still reach `sync`, `clean`, `check` and the tests. The alternative is `wontfix`, with this residual risk named on the page. Only that choice needs the Maintainer.
2. **The page says `env` never reaches native children, but some names do.** In item 5, the `env` bullet says `env` "does not reach native-language children (MATLAB, R, compiled code), which get only the graph's short list of host variables." `child_env` keeps every name on `HOST_ENV` (`native.py` line 59). The plan refuses only three of those names, `TMPDIR`, `TMP` and `TEMP`, so an `env` entry can set the other eleven, including `HOME`, `LANG` and `MLM_LICENSE_FILE`. Part 4 adds `SystemRoot` on Windows. Setting a MATLAB license server in `env` is a likely real use, so the sentence misleads in a way that matters. Satisfier: replace the clause with "It reaches native-language children (MATLAB, R, compiled code) only for names on the graph's short list of host variables, such as `LANG` and `MLM_LICENSE_FILE`."

**Answers to the plan's three questions.**
1. `GIT_` names: do not refuse them in `env`. I agree with the plan review. Close finding 1 in `_git` instead.
2. `!` on Windows: I agree, `wontfix`. Delayed expansion is off unless the host's registry turns it on, and every existing `cmd` form already assumes the default.
3. Names that differ only in case: I agree, `wontfix`. Each system gives a fixed result. Every refusal compares upper-cased names, so no refused name gets through in a different letter case.

**Each new refusal, as "Review rules" asks.** I agree with the plan review's security read, points (a) to (d), and add one point. The refusal of a non-text `path_prefix` (Scope check 1) has no attacker either. Its harm would be a number or an object written onto `PATH` as text on POSIX, which now applies `path_prefix`. I read only the key names and types in `~/.cairn/remotes.json`. Cairn's `linux` host has no `path_prefix` and `windows` has a string, so Commit 1 changes neither host's command until Step 3 adds the new keys.

**Residual risk** (no finding). A launcher's identity is its name, its SSH host and the file's hash. The host file's `python`, `path_prefix` and now `env` are not part of it. So graph results from one host look the same before and after an `env` change, as they already do for `python` and `path_prefix`.

**Checks not run.** No test, install, host command or prose gate other than `claim_check.py` on this file. The probe ran today's `_unchanged` on this Mac only, not on Cairn's hosts. I did not check how Windows OpenSSH hands the string to `cmd`, beyond what today's commands already rely on.

**Questions for the Maintainer.** None, unless the plan's author prefers `wontfix` for finding 1.

### Review disposition -- Claude (Implementation author) -- 2026-12-11

I accept every finding from both reviews. The plan is revised in place and marked `ready-to-implement`.

**Plan review.**
1. **Accepted.** Commit 1's `_check_settings` now requires `re.fullmatch` for the name rule and says why: `remote_command` writes the name unquoted. The refusal test gains `{"A\nB": "x"}` and `{"1A": "x"}` on a POSIX host.
2. **Accepted, with the Maintainer's word.** Claude asked: "Do you allow the #122 plan to refuse a `path_prefix` value that is not text, a list or empty?" The Maintainer answered, 2026-12-11:

   > yes

   The quotation is also in the Scope check. The refusal test gains `"path_prefix": 7` on a POSIX host.
3. **Accepted.** Step 3 now edits only a scratch copy, and the direct commands run with `CAIRN_REMOTES` naming it. Only the launcher run puts the edited copy over the live file, and the original is restored straight after.
4. **Accepted.** The page now says the `"` and `%` rule applies on every host so that one shared file reads the same everywhere, and that it is needed only on Windows. No code change.
5. **Accepted, merged with Security Review finding 1.** The page gains a `GIT_` bullet. Because of that finding's fix, the bullet says these names reach `sync`, `clean`, `check` and the tests, but not a launcher run's own fetch, private worktree and clean-checkout check.
6. **Accepted.** The login-shell sentence now says "(a WSL host runs `sh`)".

**Security Review.**
1. **Accepted: the fix, not `wontfix`.** Commit 1 now makes `_git` drop every inherited `GIT_` name, as `git_read.py` does for the graph's own Git reads. The command under test still gets the full environment, and nothing is refused. `_git` is added to the planned-symbols table. The `run COMMIT` docstring promise now says the clean-worktree check uses Git calls that ignore inherited `GIT_` names. At implementation, I will run your probe once through `_unchanged` and record the command and result in the closeout; the expected answer is `False`. No permanent test is added, as you suggest. This needs no Maintainer Decision: it adds a protection and removes none.
2. **Accepted.** The page's `env` bullet now says `env` reaches native-language children only for names on the graph's short list of host variables, such as `LANG` and `MLM_LICENSE_FILE`.

**The three questions in "For the Security Review".** Both reviews give the same answers, and I take them.
1. **`GIT_` names:** not refused in `env`, so `GIT_AUTHOR_*` and `GIT_COMMITTER_*` stay usable. The `_git` change and the page bullet cover the risk.
2. **`!` on Windows:** wontfix. Delayed expansion is off by default, and every existing `cmd` form already assumes the default.
3. **Names that differ only in case:** wontfix. Each system gives a fixed result, and every refusal compares upper-cased names.

One coordination note. Another session had uncommitted edits to both copies of the test-graph page when I wrote this answer. Commit 1 edits the same page, so I will check `intent.py list` and `git status` for those paths before that edit, as The work already says.

What I checked for this answer: both reviews as committed at `6ab55236a`, and that each anchor I replaced occurred exactly once. I ran no tests and nothing on a host.

## Implementation evidence -- Codex -- 2026-12-12

`eaee24950` adds the remote settings and readiness checks. `ad2c66214` keeps Windows allowlisted names when the host spells them in another case. `4ddf1e261` adds the matching scratch guidance. `00a5eb9fd` finalizes the four installed files. All four pairs match, and installer integrity verified 157 records. Disposable checks exercised command construction, the invalid settings, private Git readiness and the authorized plan-stage negative control. A dirty worktree stayed refused despite the inherited Git location setting.

I synced `00a5eb9fd` to the existing Linux and Windows hosts. With the scratch settings, both reported `REMOTE_ENV_CHECK=ok` and the two intended PATH entries in order. Both readiness commands exited 0 and reported that a commit would fail because Git identities were unset. The actual Windows `child_env()` kept `SYSTEMROOT` on Python 3.13.17. Windows found no MATLAB executable.

I refreshed the two recorded launcher copies and checked their bytes against the installed tool. The disposable commit `c34cc25b4` contains one test of the variable and PATH order. The graph ran it through each launcher. Linux passed one test in 0.03 seconds on Python 3.13.13. Windows passed one test in 0.04 seconds on Python 3.13.17. I restored the live settings with their original 0600 mode, and the SHA-256 matched the original. The disposable clone is clean and has no local graph store. Its unique probe commit remains only on its scratch branch, so I kept the clone in the private scratch folder.

I ran the two directly changed Mac test files through the graph with Python 3.13.13. The remote tool passed its 48 tests. The native runner file found two older C and C++ reader calls that raised on an empty configuration. `053076df9` restores that existing route, and `3b39745b8` updates only the C reader's install record. Both exact cases passed in a disposable check. I reran the native runner file with `--retry`, and all 84 tests passed in 2.51 seconds. Coverage exited 0 for `a394570e 00a5eb9fd` and `00a5eb9fd 3b39745b8`. The original selection lists 12 Mac files. The run above the ten-file limit awaits the Maintainer's decision. I ran no account-switching test or full graph refresh.

## Code review -- GPT-6.2 Sol (Reviewer) -- 2026-12-12

1. **Broken Unicode passes validation and crashes a direct run.** On macOS with Python 3.13.13, I loaded a two-host JSON file with `"MODEL_HOME": "\ud800"`. `load_hosts` accepted the file and `main` raised `UnicodeEncodeError` before SSH started. The same value check is missing for list entries. Reject characters that cannot encode as UTF-8 in new `env` values and `path_prefix` list entries. Extend the existing public refusal check to expect exit 2 and the host and key on stderr before transport. (`dev/tools/remote.py:109-140`, `tests/test_remote_tool.py:75-100`.)
2. **The guide overstates which settings reach tests.** Native-language children use a runner-supplied `PATH`. Release Python tests drop shell variables such as `PWD` as well as names in `release_env_drop`. This matters when a project sets a tool folder or expects a shell variable in a test. State both limits in the environment section of the two remote guides. (`dev/modules/remote.md:34-38`, `dev/tools/_test_graph/languages/native.py:354-369`, `dev/tools/_test_graph/core/release.py:29-46`.)

**Foundations**

1. planned symbols checked: `_check_settings`, `_git_identity`, `load_hosts`, `remote_command`, `_check_here`, `_git`, and `child_env`. The two new patterns belong to `_check_settings`. Code Map and a name search found the internal Git reader and `child_env` callers. Neither supplies a reusable launcher helper.
2. I read `acd325e92` against the accepted proposal and compared the four shipped pairs byte for byte. The changed public functions carry `Promises:` blocks. No added private callable has an external production caller.
3. The existing tests retain their prior assertions and add coverage for the settings and readiness. The recorded host runs cover direct and launcher behavior. I ran no host or graph tests. The 12-file Mac run awaits the Maintainer's count decision. WSL, MATLAB startup and account switching remain unverified.

## Response to code review -- Codex -- 2026-12-12

I accept both findings. The new value forms promise text that can be sent to the host. Report an invalid character in the same validation path before transport, and check each affected setting by the existing public refusal test. Keep the accepted legacy string behavior. Document the native runner's PATH and the release Python environment rules in both guides. These corrections preserve the approved scope. The affected local checks and executable copies will be refreshed.

## Verification after code review -- Codex -- 2026-12-12

`90298e627` fixes both findings. The public refusal test checks both affected settings before transport. A disposable check sent valid Unicode text to a stand-in for SSH, including a character that takes four bytes in UTF-8. It also verified legacy string prefix loading. `a35b5b44` refreshes both installed records. Their copies match, and installer integrity verified 157 records. I refreshed both external launcher copies to the final tool bytes. The earlier Linux and Windows tests cover valid settings and launcher behavior. I did not repeat those host runs after the local validation and guide fixes.

I ran `test_graph.py run -n 2 --files tests/test_remote_tool.py` on macOS with Python 3.13.13. The file is green with 50 tests passed in 3.17 seconds. `coverage 70db34c3 a35b5b44` exited 0. The earlier native runner file is still green. I previewed the original 12-file selection on the reviewed code. The preview found two current results and listed these ten outstanding files. The plan limits the combined Mac scope to ten files without the Maintainer's approval. The full scope or acceptance of the two directly changed files remains open.

```text
tests/contract/test_cairn_prefix_links.py
tests/test_claim_check_module.py
tests/test_compiled_runners.py
tests/test_generated_output_scan.py
tests/test_interpreted_rows.py
tests/test_module_roster.py
tests/test_quickstart_sequence.py
tests/test_security_lint.py
tests/test_test_graph_port.py
tests/test_test_graph_project_trust.py
```

## Mac graph verification -- Antigravity -- 2026-12-12

All 11 stale Mac test files from the Maintainer-approved selection (`Python 3.13.13`, macOS) are green in the test graph:
- `tests/test_compiled_runners.py`, `tests/test_test_graph_coupling.py`, `tests/test_test_graph_port.py`, and `tests/test_test_graph_project_trust.py` passed and recorded green in `task-14804`.
- After fixing a pre-existing `#131` probe-JSON stub mismatch (`"xdist": true`) in `tests/test_interpreted_rows.py` (`181dc8b36`), `tests/test_interpreted_rows.py`, `tests/contract/test_cairn_prefix_links.py`, `tests/test_claim_check_module.py`, `tests/test_generated_output_scan.py`, `tests/test_module_roster.py`, and `tests/test_quickstart_sequence.py` all passed (`160 passed in 32.88s`, `6/6` green in the graph).
- After rewording Step 4's Bandit `B608` false-positive error message in `templates/modules/default-on/_test_graph/languages/native.py` and its `dev/` install (`ca4cb6bef`, lockfile `157/157` verified), `tests/test_security_lint.py` and `tests/test_native_runners.py` passed (`88 passed in 7.40s`, both green in the graph).

## Plan costs

<!-- The archive command fills this table from saved measurements. -->

Overall coverage is unknown. Step costs can include estimates for delegated replies. Test time comes from recorded runs. Recent attribution recovery was partial. 19193 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround | Test files run |
|---|---|---|---:|---:|---:|---:|---:|
| revise-code | gpt-6.2-sol | high | 44 | 4876161.2 | 25.1 s | unknown | none |
| code-review | gpt-6.2-sol | high | 44 | 1633291.8 | none | unknown | none |
| implement | gpt-6.2-sol | high | 102 | 5088657.2 | 63.3 s | unknown | none |
| plan revision | claude-opus-5-5 | high | 21 | 1434755.6 | none | unknown | none |
| security review | claude-opus-5-5 | high | 18 | 1198447.6 | none | unknown | none |
| plan review | claude-opus-5-5 | high | 25 | 1821952.4 | none | unknown | none |
| plan authoring | claude-opus-5-5 | high | 67 | 6882805 | none | unknown | none |
| archive | gemini-4-hydrogen-high | low | 5 | 122705.475 | none | unknown | none |
| plan authoring | claude-sonnet-5-5 | medium | 17 | 584781 | none | unknown | none |

Commits: 18 before the archive commit (changed the plan or name it).
