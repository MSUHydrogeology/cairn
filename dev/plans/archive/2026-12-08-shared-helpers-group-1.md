# Plan: Shared helpers, group 1 (loaders, display escape, reads, writes, Meter lock)

**Source proposal**: dev/proposals/2026-12-08-claude-one-set-of-shared-helpers.md
**Status**: archived
**Plan review**: required(Internal)
**Opened**: 2026-12-08
**Rules that apply**: `dev/rules/testing.md`, `dev/rules/protected-surfaces.md`, `dev/rules/conventions.md`

The proposal stays active: plans for groups 2 and 3 follow. Tier: standard (Decision `f62906a57`). This plan edits no `git_read.py`, no `_session/interpreter.py` and no `install/_scaffold/` file, so the `testing.md` line 27 edit and the Security Reviews belong to groups 2 and 3.

## Build summary

The graph, the Meter, `prose_diff.py`, `intent.py` and `session.py` use one copy each of the package loader, the display escape, the link-refusing read, the atomic write and the lease lock, and the Meter's lock moves onto the lease lock.

## What exists

Read at `fdca5975f`; one timing run, no test file run. `import session` took 0.04 s and `import meter` 0.04 s on this machine (three and two runs), so loading `_session/` from a new caller is cheap.

- **Loaders.** `session._load_package` and `meter._load_package` are the same body with different names. `intent._load_engine` adds a fixed module name and `__cairn_claims_origin__`. `board._trusted_intent_engine` loads the `intent.py` facade and calls its loader; it holds no package-loading code.
- **Reads.** `contained._read_regular_bytes(path, limit, *, root)` checks every folder from the filesystem top down to the file, including those above `root`. The Meter checks only the account folder and the file; the graph checks the file and where it resolves. A home or checkout under a linked path passes today and would be refused by the shared read.
- **Graph reads that follow links.** `_stat_regular` (6 call sites), `_read_capped` (4) and `_hash_file` use `os.stat` and read `pyproject.toml`, `environment.yml` and checkout files, where a link is allowed and a non-regular file is never opened. Only the graph does this job; the Maintainer's words (proposal Context) decide that it moves onto the shared read as one option.
- **Writes.** `_write_replacing` creates a sibling exclusively (`.cairn-write-*`), keeps a replaced file's mode and does not sync. Four graph writers do the same job by `mkstemp` and `os.replace`: `_write_recipe`, the format-11 conversion, `write_board` (retries `os.replace` on Windows `PermissionError`; checks the store and runs `prepare` between write and replace; `published` runs after) and `select.init_table` (writes the canary folder between write and replace).
- **Lock.** `HandoffLock(root, agent)` fixes its path (a handoff lock file in the project's state folder), mode `0o644`, and a message about handoffs. Its `release` unlinks the path whatever it holds. The Meter's `_release_lock` unlinks only its own token. The Meter's `ledger_busy` and `ledger_unavailable` codes are the only text its receipt shows.
- **Escape.** `_safe` returns printable text unchanged. `encode_display` also escapes `\`, `|`, tab and invisible code points. `prose_diff._escape` writes `\uXXXX` for categories Cc, Cf, Zl and Zp.

## The work

One commit per step, each revertable, exact replacement, no shims. Each commit refreshes its files' twins (under `templates/skills/_lib/`, `templates/modules/default-on/_graph/` or `templates/modules/team-gated/`) and their `dev/.cairn/cairn-lock.yml` rows, as `8682045a2` did. Each new option gets a `Promises:` line and one test in `test_session_contained.py`, `test_session_lock.py` or the new loader test; a missing or linked `_session/` gives a named refusal from each caller, shown once with a planted case.

1. **Before.** Save to the scratchpad, not committed: the Meter's fixture receipts and ledger bytes (as the Meter plan's step 1); graph `select_tests` and `result_keys` over the last 20 commit pairs; the lines the graph prints for a planted name containing `\`, `|`, a tab and an invisible code point; `import` time of `session` and `meter`; wall time per named test file in "Shown working". More than ten files needs the Maintainer's yes with host, list and time.
2. **Loader.** `repo_root.load_package(tool_dir, package, module_name, *, attrs=None)` holds the checks and cache logic now in `session._load_package`; it sets `__cairn_tool_dir__` and `__cairn_tool_rel__` as today. `session.py`, `meter.py` and `intent.py` keep only the sibling check that loads `repo_root.py` (about 10 lines) and one call. `board._trusted_intent_engine` stays: it loads a facade, not a package. The graph and `prose_diff` are callers too. `select._kernel()` finds `repo_root.py` beside the tool folder (`dev/tools`, three levels up from `core/select.py`), refuses it if missing or linked, then calls `load_package(tool_dir, "_session", ...)` on first use and caches it. `prose_diff` already runs `repo_root.py` into `_ROOT_API`, so it calls `_ROOT_API["load_package"]` the same way. Install order: `_session/` and `repo_root.py` are unconditional rows; the graph and `prose_diff` modules install after them. Refusals: the graph stops with `test graph: the session kernel (_session/ beside the tools) is missing or linked; refusing to run`; `prose_diff` exits 2 with an `INCOMPLETE:` line on stderr naming the same cause. Test: a missing and a linked `_session/` is refused, once per caller (the three launchers, the graph, `prose_diff`).
3. **Display escape.** `select._safe` and `prose_diff._escape` call `encode_display` from the loaded `_session`. The eight `{_safe(x)!r}` lines print the encoder's output without `!r`; they are listed in the commit. `select._kernel()` and `prose_diff` get `_session/` as step 2 describes. Lines that print a name with `\` or `|` now show it escaped (D3 as accepted, one case wider); `prose_diff` shows `\xNN` where it showed `\uXXXX` (D5).
4. **Reads.** `contained._read_regular_bytes` gains three options: `one_link=True` (refuse a hard-linked file; the Meter's account read), `trusted_root=True` (do not walk above `root`; default off, today's walk) and `follow_links=True` (stat and read through a link; refuse and never open a file that is not regular; default off). The Meter's `_read_limited` and `_read_account_json` become wrappers that pass `root` as the account folder, `trusted_root` and (account read) `one_link`, and map errors to the same `Unavailable` reason. The graph's `_read_json` passes the store as `root` and `trusted_root`; `_stat_regular`, `_read_capped` and `_hash_file` become wrappers over the read with `follow_links`, `trusted_root` and the checkout as `root` (`_hash_file` hashes the bytes read whole; the implementer checks the largest file it is called on). `_is_plain` and `_store_is_plain` use `_assert_not_linked` inside a `try`. `_is_link` becomes the shared redirect check (D4).
   *Threat, `trusted_root`:* the attacker is a process that can swap a folder above the account folder, store or checkout; it can already rewrite what is inside, so the walk above `root` protects nothing the caller's own checks leave open, and the option only restores the narrower walk those callers use today. Callers: the Meter and the graph, nothing else. Without it a user whose home or checkout sits under a linked folder (macOS `/tmp`) would see the Meter and graph refuse. Test: a link above `root` is read with the option and refused without; a link below `root` is refused with it.
   *Threat, `follow_links`:* the attacker is a checkout whose `pyproject.toml` or `environment.yml` is a link to another file; harm, that file's bytes reach the graph's settings or hash. The graph does this today; the option adds no new reach and keeps the "never open a non-regular file" rule. Test: a link to a regular file is read; a link to a FIFO is refused unopened; both refused without the option.
5. **Writes.** `_write_replacing` gains `mode=None` (given: set on the new file, over the kept mode), `sync=False`, `retries=0` with `pause` (retry `os.replace` on `PermissionError`, the graph's Windows case) and `before_replace=None` (a callable run after the bytes are written and before the replace; if it raises, the old file stays and no temporary file is left). The Meter's ledger write passes `mode=0o600, sync=True`. The graph's `_write_recipe`, the format-11 conversion, `write_board` and `select.init_table` call it: `write_board` builds its bytes first (reading the board under the writer lock as now), then passes its store and name checks and `prepare` as `before_replace` and its retries as `retries`, and runs `published` after; `init_table` writes its canary folder in `before_replace` and removes it if the hook or replace fails, as now. Store writes pass `mode=0o600`. The implementer checks nothing else lists the old `*.tmp` or `.ledger-*` temporary names.
   *Threat:* `before_replace` and `retries` only add checks or repeat the same replace; they relax nothing. Test: a hook that raises leaves the old file and no temporary file; a replace that fails once with `PermissionError` then succeeds with `retries=1`.
6. **Meter lock.** `HandoffLock` takes `path=None`, `mode=0o644` and `foreign_after=None`. A lease older than `foreign_after` seconds is reclaimed even from another host; a live holder on this host is never taken over. `release` removes the file only if it is still the one this lock created (compare the held descriptor's inode with the path), so a reclaimed holder cannot delete the new holder's lock. The Meter replaces `_take_lock` and `_release_lock`, maps `LifecycleError` to `ledger_busy` or `ledger_unavailable`, and passes `foreign_after=900` (today's takeover time). Its hold time is not measured (a refresh writes the account ledger, so none was run for this plan); instead `_scan_approved_sources` calls a Meter-side `beat()` after each source file, and `beat` calls `lock.heartbeat()` when 60 seconds have passed since the last one, so a long run keeps its lease whatever its length. The reclaim notice goes to stderr only. The graph's writer lock stays (proposal item 2).

**Behaviour changes** (the one list; the upgrade note copies it): the Meter lock rules (D2: a live holder on this host is never taken over; another host's lock is reclaimed after 900 s); the display escape also escapes `\` and `|` (D3); the Meter and graph refuse every Windows reparse point (D4) and a junction in a store path; `prose_diff` prints `\xNN` (D5); the graph's JSON reads refuse a file that changes during the read; the Meter and graph write temporary files named `.cairn-write-*`; store files and a new `pyproject.toml` keep owner-only mode where they had it. A user whose home or checkout is under a link sees no change.

Documents: the graph and Meter module pages and twins for the behaviour changes above; the `CHANGELOG.md` upgrade note, copied from the list above, at its serialization point at closeout. No doctrine under `docs/methodology/`.

## Scope check

The proposal's group 1, with no kept copy beyond the proposal's own (the graph's writer lock). The Maintainer's quoted words ("small differences ... easily accomodated"; "Every piece of unique code is another thing to maintain") move the graph's link-following reads, `write_board` and `init_table` onto the shared helpers, each with one option. The board loader is not a copy (it loads a facade), so it stays. Options added that the proposal did not name: `trusted_root`, `follow_links`, `retries`, `before_replace` and the lock's `release` identity check. The estimate of about 295 net lines was made before these options and is not promised.

## Shown working

Before and after equal on the step 1 fixtures, apart from the listed behaviour changes. Existing tests that guard the moved code: `tests/test_session_contained.py`, `test_session_lock.py`, `test_session_encoder.py`, `test_session_split.py`, `test_meter.py`, `test_meter_split.py`, `test_test_graph_store.py`, `test_test_graph_port.py`, `test_intents.py` and the prose tool tests in `tests/security/test_prose_tools.py`; they are updated by exact replacement where a moved name or the `\u` escape appears. New: one parameterized test per new option in the three shared files' tests (`one_link`, `trusted_root`, `follow_links`, `mode`, `sync`, `retries`, `before_replace`, `path`, `foreign_after`, the release identity check, the loader refusals). The planted cases are a hard-linked file, a linked folder above and below the root, a link to a FIFO, a killed holder, a live holder and a foreign holder past the bound. Windows and Linux are not run.

Prose gates for the module pages: `python tests/check_cairn.py`; `python dev/tools/claim_check.py` on this plan before commit.

## Plan review -- Claude (Plan reviewer) -- 2026-12-08

I read the plan, the proposal's Decision and body, and in the tree at `e58980ad5` the code the plan cites: `contained.py` (`_write_replacing`, `_ordinary_path_components`, `_read_regular_bytes`), the graph's `store.py` (`_read_json`, `write_board`, `_stat_regular`, `_read_capped`, `_hash_file`), `select.init_table` and `_meter/config.py`. I ran no test file. Findings (six):

**Scope check against the Maintainer's words.** The Decision accepts the proposal "with those tiers" and does not itself speak to kept copies. The words that do are in the proposal's Context, quoted from the Maintainer: "The reasons you listed are small differences, and things that can be easily accomodated" and "Every piece of unique code is another thing to maintain." The proposal's own test (item 2) is that a kept copy needs another caller doing the same job.

1. **Two of the plan's four differences keep a copy for a reason of the kind the Maintainer rejected, and the plan does not apply the proposal's test.** (a) `_stat_regular`, `_read_capped` and `_hash_file` stay because they "follow links on purpose". That is one option away from the shared read (a `follow_links` form), which is the "small difference, easily accommodated" case; the proposal counted `_stat_regular` (13) and `_read_capped` (11) among the 64 graph read lines to delete. Whether it stays may be right (one caller, `_hash_file` hashes in chunks, which `contained` does not do), but the plan gives no caller count and no line cost, so the Maintainer cannot judge it. (b) `write_board` stays for "Windows retry and hooks". The retry is one loop that could be an option; the hooks run between the check and the replace, so that part may truly be graph-only. The plan should say which of the two stops the move. For each of (a) and (b), state the lines kept, the other callers doing the same job (none, if true), and put the choice to the Maintainer; it is a scope reduction from the accepted proposal and a plan review cannot grant it (`dev/agent_collaboration.md` > "Working tree and commits"). Differences 1 (the board loader is a facade loader) and the lock identity check are not in this class; I confirmed `board._trusted_intent_engine` holds no package-loading code.

2. **`init_table` is dropped without a word.** The proposal names three write sites inside larger functions (`write_board`, `init_table`, the format-11 conversion). Step 5 covers the format-11 conversion and `_write_recipe`, keeps `write_board`, and says nothing of `select.init_table`, which does its own `mkstemp`, write and `os.replace` of `pyproject.toml` (about line 2929). Move it or list it as a kept copy with the reason.

**Gaps in the arc.**

3. **The graph and `prose_diff` get no way to load `_session/`.** Today neither `select.py`, `store.py` nor `prose_diff.py` loads `_session` (no match for `_session`, `load_package` or `_kernel` in them), so step 3 and step 4 add a new dependency, and the plan names a loader only for "launchers" in step 2 (`session.py`, `meter.py`, `intent.py`). Step 3 says `select.py` holds a `_kernel()` function without saying what it calls: `repo_root.load_package` (then the graph must first find `repo_root.py`), or something else. The plan's "refused once per launcher" test and the Decision's "a missing or linked `_session/` gives a named refusal from each caller" need the graph and `prose_diff` as callers. Name the call, the install-order assumption (graph is default-on, `_session` is unconditional), and the refusal text for each.

4. **`trusted_root=True` weakens the shared read and is not in the proposal.** `_read_regular_bytes` walks every folder from the filesystem anchor down; the plan's option turns that walk off above `root`, in the helper the proposal calls the trust root. The proposal's item 7 lists only options that tighten; this one relaxes. Per the Review rules, a new refusal in the upgrade path needs the attacker, input, harm and test: here the refusal is the one the Meter and graph would newly raise on a linked home or checkout path. The plan states only that such a path "would pass today", not who is protected by the walk or why the old check was narrower, and does not say whether the graph's `_read_json` and `_is_plain` also pass `trusted_root` (step 4 says the Meter does). Two ways to close it: take the stricter walk and list it with D4 in the upgrade note (a user whose home or checkout sits under a link would see the Meter and graph refuse; say how many such paths exist on the platforms Cairn names, for example macOS `/tmp`), or keep the option and give its threat paragraph and a planted test. Say which callers pass it.

5. **Behaviour changes are listed in two places that disagree.** The step list names D3, D4, D5 and the `.ledger-*.tmp` rename; the Documents paragraph names D2, D3, D4, D5 for the upgrade note. The graph's wider read refusal (step 4: `one_link`/walk) and the Meter's lease rule change (D2) are not in step 6's list. Pick one list, in the plan body, and let the upgrade note copy it.

**Smaller.**

6. **Step 6's heartbeat is conditional on a timing run the plan has not done.** "If `meter.py refresh` exceeds a third of 900 s, the scan loop calls `heartbeat()`" leaves the code shape open and leaves the 900 s itself open ("unless the timing below says otherwise"). Run the timing in step 1 ("Before") and write the answer into the step, so the implementer does not choose.

**Foundations** (one line each):

1. **What already exists?** The plan reads the code well (it found the board loader is not a copy and that `.cairn-write-` is already the shared prefix); it missed that the graph has no `_session` loader today and that `init_table` writes a file.
2. **Is the arc complete?** No: findings 2 and 3 (an unplaced write site, an unnamed graph and `prose_diff` loader), plus the open heartbeat of finding 6.
3. **Is there a simpler set of changes?** Fewer kept copies is the simpler set, and what the Maintainer's words ask for: findings 1 and 4 each trade one more shared option against one kept copy or one relaxing option; the plan should price both and let the Maintainer choose.

## Response -- Claude Sonnet 5.5 (Developer, plan author) -- 2026-12-08

The body is consolidated in place. Nothing was run.

- **1 accepted, with the Maintainer's words applied.** The graph's link-following reads move onto the shared read as `follow_links`; `write_board` moves with `retries` and `before_replace`. No kept copy; threat lines and tests are in steps 4 and 5.
- **2 accepted.** `select.init_table` moves in step 5 (canary folder in `before_replace`).
- **3 accepted.** Step 2 names the call, the install order and each refusal for the graph and `prose_diff`.
- **4 accepted: option kept.** The threat paragraph in step 4 shows the walk above `root` protects nothing the caller's own checks leave open; callers are the Meter and the graph. A planted test covers it.
- **5 accepted.** One behaviour-change list in step 6; the upgrade note copies it.
- **6 accepted.** No timing run (it writes the user's ledger); the lease is renewed during the scan every 60 seconds, so no hold time needs measuring.

## Implementation closeout -- Claude Sonnet 5.5 (Developer) -- 2026-12-08

Commits: step 2 `94f3bd32f`, step 3 `56893360c`, steps 4 to 6 and the module pages in the commits that follow them, and `3dd93966e` (more sharing and the CHANGELOG upgrade note, which copies the behaviour-change list). Status went from ready-to-implement to awaiting-code-review in one commit; no separate `implementing` commit was made.

**Step 1, taken after the fact.** "Before" is a detached worktree of `6a678550f`, "after" is the tree at `717365b9c` (the last of steps 2 to 6; the Meter reads in `3dd93966e` came later and passed `test_meter`).
- Meter: a start refresh, a refresh with a Codex, Claude and Antigravity log, and a repeat, on one synthetic home with fixed clocks. Receipts and the project export are byte-identical. The ledger differs only in each log's `ino`, `mtime_ns` and `ctime_ns` (file-system values that change on every run); no other field. Ledger mode `0o600` and only `ledger.json` left in the folder, both times.
- Graph: `select_tests` and `result_keys` over the 20 commit pairs ending at `6a678550f`: all 20 equal (hashes of both outputs).
- Planted name with a backslash, bar, tab and invisible code point: before `refused: "'a\\b|c\td\u200be'" is not a commit here`; after `refused: a\x5cb\x7cc\x09d\u200be is not a commit here` (D3).
- `import` time: `session` 0.04 s before and after; `meter` 0.051 s before and 0.070 s after (it now loads `_session` too).
- Wall time, per group of files (per-file times were not taken): five graph files 124.1 s before, 135.4 s (step 3), 138.1 s (step 4), 141.1 s (step 5); six session and Meter files 10.8 s before, 10.6 s after. The select run over 20 pairs took 381 s before and 378 s after. The five graph files take about 10% longer. I looked again after the code review (see the second Response): it is a fixed cost of about 25 ms per graph process start, not one slow call.

**Found outside scope, with a Home.**
- `_intent/record_io.py` (own temporary file, `O_EXCL` and `os.replace`, near line 829) and `exact_replace.py` (`.cairn-replace-*.tmp`): Home: proposal group 3.
- `_intent/shared.py` and `_intent/hooks.py` (own link and reparse checks): Home: proposal group 3 (already named there).
- `git_read.py` (`_checked_bytes`, `_is_reparse`) and `_session/skill_copies.py` (`_assert_fanout_contained`) and `_session/contained._has_symlink_component`: Home: proposal group 2.
- The graph's tracked-file read in `select.py` (`_read_tracked`, a streaming digest with no size cap), the link checks in `core/store.py` (listing, near line 1640), `languages/python/runner.py`, `languages/python/environment.py` and `languages/matlab/runner.py` (`_read`, `_plain_open`): Home: the tracked-file read goes to group 2 and the link checks to group 3, by the Maintainer's direction of 2026-12-09 in the proposal; group 3 adds the streaming option on the shared read.
- `languages/python/plugin.py` writes a worker report by temporary file and `os.replace`; it runs inside pytest without the session kernel: Home: group 3 (Maintainer's direction, 2026-12-09).
- The Meter's streaming and directory-walk reads (`_meter/linereader.py`, `_meter/scan.py`, `_O_NOFOLLOW` and `_DIR_FD_WALK`): Home: group 3 (Maintainer's direction, 2026-12-09). The graph's writer lock stays (proposal item 2).

**Consequence of `_kernel()`, checked.** The graph now needs `_session/` and an `AGENTS.md` above the tool folder. `~/Modeling/cairn-reference-runs/matlab/dev/tools` holds `_graph/`, `repo_root.py`, `test_coupling.py` and `test_graph.py` and no `_session/`; the repository has no `AGENTS.md`. Today it still runs, because its copy of the graph is the old one (`select` run in place printed its usual line, nothing written). I copied that repository's tracked files to the scratchpad, put this tree's graph files over them and ran `select`: it refused with exit 2 (`test graph: the session kernel (_session/ beside the tools) is missing or linked; refusing to run (... has no AGENTS.md ...)`); with an `AGENTS.md` added it refused again for the missing `_session/`; with both it ran. So a refresh of that repository must copy `_session/` and add an `AGENTS.md`. The first line says "missing or linked" even when the cause is a missing `AGENTS.md`; the cause is in the parentheses. I did not edit that repository.

**Where the code differs from the plan text.**
- The eight `{_safe(x)!r}` lines lost their quotes (plan: "without `!r`").
- `trusted_root` checks the root folder itself as well as what is below it; `follow_links` does not use `root`.
- `write_board` re-reads the stored graph once before the first replace, not before each retry.
- `LockHeld` lives in `_session/shared.py` beside `LifecycleError`, because `lock.py` binds its imports last.
- A lock whose payload is missing `heartbeat_at` takes the file's age; an explicit `0.0` still means expired.
- The Meter reads of `intents.jsonl` and the project price file also moved onto the shared read (more sharing, above).

**Remaining.**
- Not run: Windows and Linux; a full Meter refresh against a real ledger; the whole suite; the install and upgrade tests beyond `test_module_merge_lockfile`, `test_lockfile_provenance`, `test_skills_install`, `test_session_split`. I did not check that `_session/` installs before the graph in a fresh adopter tree.
- `dev/modules/test-graph.md`'s lock row (non-verbatim) and `dev/measurement/README.md`'s were left as they were.
- `tests/check_cairn.py` still reports one issue that predates this work (line 100 of `dev/measurement/README.md` cites the retired Meter export file).
- Code review fixes: see the Response after the review. Not run after them: Windows and Linux, the rest of the suite.
- Old claims by `claude-e4f56026` from the finished split-session plan remain in the intent log; I released none.

## Code review -- Claude (Code reviewer) -- 2026-12-08

I read the committed range `94f3bd32f^..2cae973ce` in a detached worktree: `repo_root.load_package`, `_session/contained.py`, `lock.py`, `shared.py`, the Meter (`config.py`, `ledger.py`, `pricing.py`, `stages.py`, `scan.py`, `meter.py`), the graph (`select.py`, `store.py`, `cli.py`), `prose_diff.py`, `intent.py`, the new tests and the CHANGELOG note. I ran ten test files with the cairn env (`test_package_loader`, `test_session_contained`, `test_session_lock`, `test_meter`, `test_meter_split`, `test_session_split`, `test_facade_loader_cleanup`, `security/test_prose_tools`, `test_intents`, `test_test_graph_store`): 260 passed, 1 skipped. I did not run Windows, Linux, the rest of the graph files or a real-ledger refresh. Findings (five), most important first.

1. **A linked Meter account folder is now refused, and the behaviour list does not say so.** `_read_limited` (ledger read, `scan.py` lines 1029 and 1181) used to open the ledger path with no link check. It now calls `_read_regular_bytes(..., root=path.parent, trusted_root=True)`, which `lstat`s the root itself (`contained.py`, the `trusted_root` branch). I planted `real/ledger.json` and a link `meter -> real` and called the read both ways: `real` returned the bytes, `meter` was refused (`refusing redirected or reparse path: .`). So a user whose `~/.cairn/meter` is a link (relocated, or kept in a synced folder) now gets `ledger_invalid` on every refresh; the CHANGELOG line "a home or checkout under a linked folder ... sees no change" covers only folders above the account folder. Either name this case in the one behaviour list and the note (the Meter's config reads already refused a linked parent, so a stated refusal is consistent), or let `trusted_root` skip the root's own link check for the ledger read. The Maintainer's choice; the plan's step 4 threat paragraph does not cover it.

2. **A concurrent append to `dev/intents.jsonl` now drops the stage capture for that refresh.** `stages._capture_project_stages` moved from one plain read to `_read_regular_bytes`, which compares size, mtime and ctime before and after (`_stat_key`, "regular file changed during the read"). Other sessions append to that log while the Meter runs, so an append inside the read window raises `OSError`, which the new `except (OSError, ...)` maps to `attribution_unavailable`. Before, the read returned a prefix. The window is a few milliseconds and the failure is a degraded receipt, not a wrong one, so I rate it low; it belongs in the behaviour list beside "the graph's JSON reads refuse a file that changes during the read" (the note names the graph, not this Meter read). No test plants it.

3. **`HandoffLock.acquire` leaves a file and an open descriptor if the first write fails.** After the exclusive open, `os.write(self._fd, ...)` (`lock.py`, `acquire`) has no handler. The Meter's old `make()` closed the descriptor and unlinked the empty lock on a short or failed write ("no empty lock is left behind"). Now a full disk leaves an empty `ledger.lock` and a leaked descriptor, and the next refresh reads `{}`, sees no holder, and answers `ledger_busy` until the file's mtime is 900 s old (the `heartbeat_at`-missing path). That path is the documented fallback, so the result is a 15-minute delay on an unusual failure, not a lost lock. The plan's step 6 says the Meter replaces `_take_lock`; the lost cleanup is not in its list of differences.

4. **`write_board` reports any `PermissionError` as "the graph file is in use".** `before_replace` now runs `prepare()` and `_read_store_file` inside `_write_replacing`; a `PermissionError` from either propagates out of the same `try`, and `store.write_board` catches `PermissionError` around the whole call and prints `nothing recorded: the graph file is in use`. Before, the retry loop caught only the `os.replace`. The closeout names the moved re-read but not this widened catch. It changes a message, not a refusal.

5. **Upgrade note and one print line lag the code.** (a) The note says the Meter "refuse[s] every Windows reparse point". The shared read does (`inspect` in `_ordinary_path_components` also tests `FILE_ATTRIBUTE_REPARSE_POINT`), but the Meter's streaming walkers (`linereader.py`, `scan.py:269`) still use `_is_link`, which is the tag-limited `_redirect_or_reparse`; the closeout puts those under group 4, so say "its config, ledger, price and work-log reads". (b) `languages/python/runner.py:115` still prints `{select._safe(...)[:60]!r}`, so a name with a backslash prints doubled escapes (`\\x5c`); step 3 listed eight lines and this is a ninth.

**What I tried to break and could not.** The loader refuses a missing, linked and misplaced package without running its code, and a failed load leaves no module (`test_package_loader` passes). `follow_links` never opens a FIFO (`test_session_contained`); `trusted_root` still refuses a link below the root. `release` compares the held descriptor with the path, so a reclaimed holder leaves the new lock (`test_a_reclaimed_holder_does_not_remove_the_new_holders_lock`). A live holder on this host is never taken over, with or without `foreign_after`. A hook that raises leaves the old file and no `.cairn-write-*` temporary. `_hash_file` now reads whole, but its two callers (`store.py` lines 1449 and 1454) hash settings and program files; I did not measure their sizes.

**Still uncertain.** Whether the two-process reclaim race (A unlinks a stale lock and creates; B, which read the same stale lock earlier, unlinks A's new one) is closed: it was open before in the handoff lock and the Meter's `os.unlink` takeover, and the plan does not claim to close it. Windows `os.path.samestat` in `release` is untested here. The closeout's 10% graph slowdown is unexplained; I did not time it.

## Response to the code review -- Claude Sonnet 5.5 (Developer) -- 2026-12-08

Fixes are in `68d480a32`. Tests: `test_meter`, `test_session_lock`, `test_session_contained`, `test_package_loader`, `test_meter_split` 137 passed; five graph files 203 passed.

1. **Linked Meter account folder: fixed, restoring the old behaviour.** `_read_limited` (ledger reads) now uses the shared read with `follow_links`, as the old Meter did (no link check, a non-regular file still refused unopened). The config and price-file reads keep refusing a linked folder, as they always did. Planted test: `test_the_ledger_is_read_through_a_linked_account_folder`.
2. **Append during the work-log read: fixed by one retry.** The retry was simpler than reading to the size at open, because the shared read compares file identity before and after. A second failure still reads as `attribution_unavailable`. Test: `test_an_append_to_the_work_log_during_the_read_does_not_drop_the_stage_capture`.
3. **First-write failure in `HandoffLock.acquire`: fixed.** It closes the descriptor, unlinks the empty lock and re-raises; a short write counts as a failure. Test: `test_a_failed_first_write_closes_the_descriptor_and_leaves_no_empty_lock`.
4. **`write_board` message: fixed.** "The graph file is in use" prints only once the checks before the replace have passed; an earlier `PermissionError` takes the generic refusal. Test: `test_only_the_replace_being_refused_reads_as_the_graph_file_in_use`.
5. **Note and print line: fixed.** The CHANGELOG sentence now names the Meter's config, price and work-log reads and the graph's store reads (the ledger read follows links again, per finding 1). `languages/python/runner.py:115` prints without `!r`. That file had uncommitted edits from plan (b) in the tree; my change touched one line and I committed only it (the other session's edits were not in my diff).

**Graph slowdown: looked, cause found, not removed.** I timed `test_test_graph_port.py` in detached worktrees at `6a678550f` and `2cae973ce`, two runs each with `-n 4`: 99.4 and 97.3 s before; 112.8 and 109.6 s after (about 12%). Per-test durations show the extra time spread over nearly every test in proportion to its size, with no single slow call. Each graph process now loads the shared `_session` package through `load_package`, which I measured at about 25 ms, and `_kernel()` at about 20 ms inside the graph. The graph's own helpers (`_is_plain`: 46.6 us before, 51.5 us after per call; `_safe`: under 1 us) are not the cause. The cost is the plan's design (one shared package) and I left it. I did not time Windows or Linux.

## Plan costs

Overall coverage is unknown. Recent attribution recovery was partial. 11346 project replies have no plan assignment.

| Step | Model | Tier | Replies | Weighted tokens | Test time | Agent turnaround |
|---|---|---|---:|---:|---:|---:|
| fix code review findings | claude-opus-5-5 | high | 6 | 502514.4 | none | unknown |
| revising-code | claude-sonnet-5-5 | medium | 27 | 1168955.2 | none | unknown |
| closeout | claude-sonnet-5-5 | medium | 5 | 244397.6 | none | unknown |
| code review | claude-opus-5-5 | high | 3 | 231455 | none | unknown |
| code review | claude-sonnet-5-5 | medium | 23 | 653422.6 | none | unknown |
| 6-meter-lock | claude-sonnet-5-5 | medium | 68 | 2639631.6 | none | unknown |
| 5-writes | claude-sonnet-5-5 | medium | 11 | 432764.5 | none | unknown |
| 4-reads | claude-sonnet-5-5 | medium | 20 | 685660.1 | none | unknown |
| implement | claude-opus-5-5 | high | 46 | 2394023.6 | 71.2 s | unknown |
| 3-display-escape | claude-sonnet-5-5 | medium | 20 | 618879.3 | none | unknown |
| 2-loader | claude-sonnet-5-5 | medium | 52 | 1331048 | none | unknown |
| implement | claude-sonnet-5-5 | medium | 40 | 859207.5 | 71.2 s | unknown |
| plan revision | claude-opus-5-5 | high | 15 | 684266 | none | unknown |
| revise-plan | claude-sonnet-5-5 | medium | 3 | 127979.6 | none | unknown |
| author-plan | claude-sonnet-5-5 | medium | 8 | 283728.2 | none | unknown |
| plan review | claude-opus-5-5 | high | 6 | 1115063.2 | 242.1 s | unknown |
| plan-review | claude-sonnet-5-5 | medium | 4 | 81250.5 | none | unknown |
| plan review | claude-sonnet-5-5 | medium | 11 | 256660.8 | 242.1 s | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-one-set-of-shared-helpers.md&#58; write plan&#44; group 1 | claude-opus-5-5 | high | 7 | 596049.4 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-one-set-of-shared-helpers.md&#58; write plan&#44; group 1 | claude-sonnet-5-5 | medium | 32 | 802221.3 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-one-set-of-shared-helpers.md&#58; record Decision | claude-opus-5-5 | high | 2 | 175626.8 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-one-set-of-shared-helpers.md&#58; author response | claude-opus-5-5 | high | 5 | 452582.6 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-one-set-of-shared-helpers.md&#58; Response to review | claude-sonnet-5-5 | medium | 4 | 160716.3 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-one-set-of-shared-helpers.md&#58; proposal review | claude-opus-5-5 | high | 3 | 257307 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-one-set-of-shared-helpers.md&#58; proposal-review | claude-sonnet-5-5 | medium | 3 | 67413.3 | none | unknown |
| dev&#47;proposals&#47;2026-12-08-claude-one-set-of-shared-helpers.md&#58; proposal review | claude-sonnet-5-5 | medium | 9 | 211201.7 | none | unknown |

Commits: 16 before the archive commit (changed the plan or name it).
